"""Reachable motion of a clevis joint with a **named pin**: the clearances that act together, the fold path with that
play taken up, and a rotation-invariant reach test against the rest of the rotor.

Why a separate module: ``clevis.play`` and ``clevis.admissible_play`` describe the joint with its nominal metal pin
(hole clearance 0.2 mm) and keep the pin fixed at the hole centre. A printed pin is 0.1-0.3 mm smaller, and a pin is
a free body between two holes. Here

- the pin's diameter is an argument: nothing is taken from the nominal interface silently;
- the outer blade's in-plane float is the **two** interfaces together (pin in the cheek holes, tongue hole on the
  pin): one diametral clearance in every direction, with the pin moved by half of it;
- that float, the axial float and the rocking are not added as independent extremes: the faces bound
  (w, rx, ry) together (``clevis.admissible_play``'s boundary), and the in-plane float is combined with the rocking
  extremes only;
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


def _moved(joint: dict, shape, uv):
    if not (uv[0] or uv[1]):
        return shape
    b3d, fr = cad._b3d(), joint["meta"]["frame"]
    return shape.translate(b3d.Vector(*(uv[0] * fr["e1"] + uv[1] * fr["e2"])))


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
        bodies = [joint["inner"]] + [_moved(joint, b, pose["pin_shift_uv_mm"]) for _, b in hardware] + [b for _, b in fixed]
        rows = []
        for a in angles:
            o = clevis.outer_at(joint, f * a, played)
            rows.append([float(a)] + [clevis.contact(o, b, v_outer) for b in bodies])
        blocked = [r[0] for r in rows if clevis.blocked(r[1:])]
        out[name] = {"pose": pose, "rows": rows, "blocked_at_deg": blocked,
                     "unresolved_at_deg": [r[0] for r in rows if any(v is None for v in r[1:])]}
    return {"names": names, "angles_deg": [float(a) for a in angles], "poses": out}


def reachable_fraction(joint: dict, pose: dict, fold_deg: float, hardware: tuple = (), steps: int = 6) -> dict:
    """How much of a pose the solids allow at one fold angle: the largest fraction (bisected) of the pose that is
    clear of the inner body and the hardware, and the body and place that limit it. 1.0: the whole pose is clear."""
    f, v_outer = joint["spec"].fold, clevis.volume(joint["outer"])

    def hits(k):
        p = scaled_pose(pose, k)
        o = clevis.outer_at(joint, f * fold_deg, clevis.outer_played(joint, p["tilt"], p["shift_w_mm"], shift_uv_mm=p["shift_uv_mm"]))
        bodies = [("inner", joint["inner"])] + [(n, _moved(joint, b, p["pin_shift_uv_mm"])) for n, b in hardware]
        found = [(n, b, clevis.contact(o, b, v_outer)) for n, b in bodies]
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
