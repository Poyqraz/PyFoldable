"""Clevis/tongue hinge on the reference blade: the independent engineer's concept (``FoldableTest.f3d``) developed
into a parametric joint. One blade plane (no axial offset): the inner blade carries two cheeks, the outer blade a
tongue between them, on one pin.

Frame and signs (the repository's blade frame): hub axis z (thrust +z), blade along +y, leading edge at −x; the
rotor turns counter-clockwise seen from +z, so the leading edge leads. Fold angle θ about the pin axis **n**
(right-handed): **θ > 0 is forward** (tip toward the leading edge), **θ < 0 is backward**. θ = 0 is the open pose.

Hinge frame at the pin point P: u along the chord toward the trailing edge, v along the span outboard, w along n.
``axis = "chord_normal"`` tilts n about the span axis by the section twist at the hinge, so the joint's layers lie
in the local chord plane of the thin, pitched blade; ``"shaft"`` keeps n parallel to the rotor axis (the engineer's
file). The centrifugal force is along v, so it has no component along n in either case.

Why the lap radius matters (``travel_law``): outside the lap radius R both blades are full thickness in the same
plane. At radius r from the pin the blade leaves a free gap of 180° − 2·asin(d/r) on the side whose edge is d from
the pin, and none for r ≤ d. The fold toward that side is therefore 180° − 2·asin(d/R) for R > d and zero otherwise.

Everything here is geometry and screening estimates. Nothing is physically qualified.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, replace

import numpy as np

from . import cad, mass
from .design import MATERIALS, STEEL, PrototypeDesign

KIT_SCHEMA = "pyfoldable.prototype.clevis_joint/1"
_trapz = getattr(np, "trapezoid", None) or np.trapz
BIG = 400.0
RPM = 2.0 * math.pi / 60.0


@dataclass(frozen=True)
class ClevisSpec:
    name: str = "CT1"
    hinge_radius_mm: float = 99.0
    pin_x_mm: float = 4.5                 # pin chordwise position from the quarter chord (+ toward the trailing edge)
    axis: str = "chord_normal"            # "chord_normal" | "shaft"
    fold: int = 1                         # +1: folds forward (stop blocks backward); −1: folds backward
    lap_radius_mm: float = 18.5           # R_t: tongue disc and cheek radius
    radial_gap_mm: float = 0.30           # slot wall and outer shoulder at R_t + this
    tongue_mm: float = 2.4
    cheek_mm: float = 1.6
    axial_gap_mm: float = 0.25            # each side of the tongue
    pin_diameter_mm: float = 4.0
    hole_clearance_mm: float = 0.20       # diametral, as the F1S metal design (hole Ø4.20)
    root_length_mm: float = 8.0           # thick root block inboard of the lap disc
    face_gap_mm: float = 0.30             # between the two bodies at the split plane
    edge_clip_mm: float = 0.4             # cheeks, tongue and root block end this far inside the fold-side edge
    tab_radius_mm: float = 11.0           # the tongue around the pin, inboard of the split: its ligaments carry the pin load
    tail_reach_mm: float = 3.0            # stop tail on the tongue, beyond R_t
    tail_half_angle_deg: float = 12.0

    @property
    def thickness_mm(self):               # the knuckle: tongue + two gaps + two cheeks
        return self.tongue_mm + 2.0 * (self.axial_gap_mm + self.cheek_mm)

    @property
    def wall_radius_mm(self):
        return self.lap_radius_mm + self.radial_gap_mm

    @property
    def hole_diameter_mm(self):
        return self.pin_diameter_mm + self.hole_clearance_mm


def identity(d: PrototypeDesign, spec: ClevisSpec) -> str:
    """Kit identity: the blade the joint is cut from (planform, print model) and the joint."""
    key = {"kind": KIT_SCHEMA, "planform": asdict(d.planform), "print": asdict(d.print_model),
           "hub": [d.hub_radius_mm, d.hub_height_mm, d.hub_bore_mm], "spec": asdict(spec)}
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()


def validate(d: PrototypeDesign, spec: ClevisSpec) -> list[str]:
    errs = []
    if spec.axis not in ("chord_normal", "shaft"):
        errs.append("axis: 'chord_normal' veya 'shaft' olmalı.")
    if spec.fold not in (1, -1):
        errs.append("fold: +1 (ileri) veya −1 (geri) olmalı.")
    for k in ("lap_radius_mm", "tongue_mm", "cheek_mm", "pin_diameter_mm", "root_length_mm", "tab_radius_mm", "tail_reach_mm",
              "tail_half_angle_deg", "axial_gap_mm", "radial_gap_mm", "face_gap_mm", "hole_clearance_mm", "hinge_radius_mm"):
        if not (math.isfinite(getattr(spec, k)) and getattr(spec, k) > 0):
            errs.append(f"{k} pozitif olmalı.")
    if not (math.isfinite(spec.edge_clip_mm) and spec.edge_clip_mm >= 0 and math.isfinite(spec.pin_x_mm)):
        errs.append("edge_clip_mm negatif olamaz; pin_x_mm sonlu olmalı.")
    if errs:
        return errs
    if spec.tail_reach_mm <= spec.radial_gap_mm or spec.tail_half_angle_deg >= 45.0:
        errs.append("Stop kuyruğu duvara radyal boşluktan fazla uzanmalı ve yarım açısı 45°'den küçük olmalı.")
    if not (d.hub_radius_mm + spec.wall_radius_mm + spec.root_length_mm + 5.0 < spec.hinge_radius_mm
            < d.planform.tip_radius_mm - spec.wall_radius_mm - 5.0):
        errs.append("Menteşe yarıçapı, bindirme diski ve kök bloğu için göbek ile uç arasında yer bırakmıyor.")
    if spec.tab_radius_mm < spec.hole_diameter_mm / 2.0 + 3.0 or spec.tab_radius_mm >= spec.lap_radius_mm:
        errs.append("Dil sekmesi pim deliğinin çevresinde en az 3 mm et bırakmalı ve bindirme yarıçapından küçük olmalı.")
    return errs


# --- frame, edges, laws -----------------------------------------------------------------------------------------
def frame(d: PrototypeDesign, spec: ClevisSpec) -> dict:
    """Pin point, hinge axes and the distances from the pin to the two blade edges, in the hinge plane."""
    rj = spec.hinge_radius_mm
    chord, twist = d.section(rj)
    alpha = math.radians(twist) if spec.axis == "chord_normal" else 0.0
    e1 = np.array([math.cos(alpha), 0.0, -math.sin(alpha)])
    e2 = np.array([0.0, 1.0, 0.0])
    n = np.array([math.sin(alpha), 0.0, math.cos(alpha)])
    sec = cad.section_points(d, rj)
    m = len(sec) // 2                                        # Selig order: upper TE→LE, then lower LE→TE
    zu = float(np.interp(spec.pin_x_mm, sec[:m + 1, 0][::-1], sec[:m + 1, 2][::-1]))
    zl = float(np.interp(spec.pin_x_mm, sec[m:, 0], sec[m:, 2]))
    if not sec[:, 0].min() < spec.pin_x_mm < sec[:, 0].max():
        raise ValueError("The pin lies outside the blade section.")
    P = np.array([spec.pin_x_mm, rj, 0.5 * (zu + zl)])
    u = (sec - P) @ e1
    return {"P": P, "e1": e1, "e2": e2, "n": n, "tilt_deg": math.degrees(alpha), "chord_mm": float(chord),
            "twist_deg": float(twist), "to_le_mm": float(-u.min()), "to_te_mm": float(u.max()),
            "blade_thickness_at_pin_mm": zu - zl}


def travel_law(edge_distance_mm: float, lap_radius_mm: float) -> float:
    """Free fold [deg] toward the edge that is ``edge_distance`` from the pin, for two full-thickness blades in one
    plane outside the lap radius (straight, parallel edges)."""
    if not lap_radius_mm > edge_distance_mm:
        return 0.0
    return 180.0 - 2.0 * math.degrees(math.asin(edge_distance_mm / lap_radius_mm))


def lap_radius_for(edge_distance_mm: float, travel_deg: float) -> float:
    """The lap radius the law needs for a given fold."""
    return edge_distance_mm / math.sin(math.radians((180.0 - travel_deg) / 2.0))


def fold_edge_distance(fr: dict, spec: ClevisSpec) -> float:
    return fr["to_le_mm"] if spec.fold > 0 else fr["to_te_mm"]


def folded_envelope(d: PrototypeDesign, spec: ClevisSpec, fold_deg: float) -> dict:
    """Two-blade rotor with both outer segments folded by ``fold_deg`` (magnitude): circumscribed diameter and the
    bounding box along and across the inner blades. Planform-level estimate from the tip and the knuckle."""
    rj, L = spec.hinge_radius_mm, d.planform.tip_radius_mm - spec.hinge_radius_mm
    th = math.radians(abs(fold_deg))
    tip = (rj + L * math.cos(th), L * math.sin(th))          # (along the inner blade, across it)
    knuckle = rj + spec.lap_radius_mm
    return {"fold_deg": abs(fold_deg), "tip_radius_mm": math.hypot(*tip),
            "circumscribed_diameter_mm": 2.0 * max(knuckle, math.hypot(*tip)),
            "length_mm": 2.0 * max(knuckle, tip[0]), "width_mm": 2.0 * max(tip[1], spec.lap_radius_mm),
            "deployed_diameter_mm": 2.0 * d.planform.tip_radius_mm}


def strip_mass(d: PrototypeDesign, r0: float, r1: float, n: int = 80) -> dict:
    """First and second mass moments of the blade between two radii from its sections (no joint features):
    mass [kg], S = ∫r dm [kg·mm], J_zx, J_zy [kg·mm²]. For the fast study; finalists use the solids."""
    rho = MATERIALS[d.print_model.material]["density_g_cm3"] * 1e-6
    rs = np.linspace(r0, r1, n)
    A, cx, cz = [], [], []
    for r in rs:
        s = cad.section_points(d, float(r))
        x, z = s[:, 0], s[:, 2]
        cr = x * np.roll(z, -1) - np.roll(x, -1) * z
        a = 0.5 * cr.sum()
        A.append(abs(a))
        cx.append(((x + np.roll(x, -1)) * cr).sum() / (6.0 * a))
        cz.append(((z + np.roll(z, -1)) * cr).sum() / (6.0 * a))
    A, cx, cz = np.array(A), np.array(cx), np.array(cz)
    w = rho * A
    return {"mass_kg": float(_trapz(w, rs)), "S": [float(_trapz(w * cx, rs)), float(_trapz(w * rs, rs))],
            "Jzx": float(_trapz(w * cz * cx, rs)), "Jzy": float(_trapz(w * cz * rs, rs))}


def centrifugal_moment(S, Jzx, Jzy, P, n, rpm: float) -> dict:
    """Moment of the centrifugal field Ω²(x, y, 0) dm about the pin point P [N·mm] and its component about n.
    + about n turns the outer blade forward."""
    om2 = (rpm * RPM) ** 2
    M = om2 / 1000.0 * np.array([-(Jzy - P[2] * S[1]), Jzx - P[2] * S[0], P[1] * S[0] - P[0] * S[1]])
    F = om2 / 1000.0 * np.array([S[0], S[1], 0.0])
    return {"force_n": F, "moment_nmm": M, "about_axis_nmm": float(M @ n), "axial_force_n": float(F @ n)}


def study_row(d: PrototypeDesign, spec: ClevisSpec, target_deg: float = 140.0, rpm: float = 6000.0) -> dict:
    """One candidate from the laws and the section properties (no solids): travel, the lap radius the target needs,
    centrifugal seating, folded envelope, knuckle size. ``reason`` says why a candidate is rejected."""
    errs = validate(d, spec)
    row = {"name": spec.name, "fold": "ileri" if spec.fold > 0 else "geri", "hinge_radius_mm": spec.hinge_radius_mm,
           "pin_x_mm": spec.pin_x_mm, "axis": spec.axis, "lap_radius_mm": spec.lap_radius_mm}
    if errs:
        return {**row, "reason": " · ".join(errs)}
    fr = frame(d, spec)
    dist = fold_edge_distance(fr, spec)
    travel = travel_law(dist, spec.wall_radius_mm)
    sm = strip_mass(d, spec.hinge_radius_mm, d.planform.tip_radius_mm)
    cf = centrifugal_moment(sm["S"], sm["Jzx"], sm["Jzy"], fr["P"], fr["n"], rpm)
    # seated when the centrifugal moment turns the blade against the stop, i.e. opposite to the fold direction
    seating = -spec.fold * cf["about_axis_nmm"]
    L = d.planform.tip_radius_mm - spec.hinge_radius_mm
    cg = np.array(sm["S"]) / sm["mass_kg"]
    float_deg = math.degrees(math.atan2(*(cg - fr["P"][:2])) - math.atan2(fr["P"][0], fr["P"][1]))   # CG vs radial
    env = folded_envelope(d, spec, travel)
    reasons = []
    if travel <= 0.0:
        reasons.append(f"bindirme yarıçapı kenar mesafesinden ({dist:.1f} mm) küçük: katlanma yok")
    elif travel < target_deg:
        reasons.append(f"katlanma {travel:.0f}° < hedef {target_deg:.0f}° (gerekli R ≈ {lap_radius_for(dist, target_deg):.1f} mm)")
    if seating <= 0.0:
        reasons.append("merkezkaç momenti kanadı stoptan ayırıyor")
    if 2.0 * spec.wall_radius_mm > 1.5 * fr["chord_mm"]:
        reasons.append(f"bindirme diski çapı kordun 1,5 katını geçiyor ({2 * spec.wall_radius_mm:.0f} / {fr['chord_mm']:.0f} mm)")
    return {**row, "tilt_deg": fr["tilt_deg"], "chord_mm": fr["chord_mm"], "edge_distance_mm": dist,
            "travel_deg": travel, "lap_radius_for_target_mm": lap_radius_for(dist, target_deg),
            "outer_mass_g": sm["mass_kg"] * 1000.0, "outer_length_mm": L,
            "cf_force_n": float(np.linalg.norm(cf["force_n"])), "cf_about_axis_nmm": cf["about_axis_nmm"],
            "seating_moment_nmm": seating, "cf_float_deg": float_deg, "seated": bool(seating > 0.0),
            "knuckle_thickness_mm": spec.thickness_mm, "bump_each_side_mm": 0.5 * (spec.thickness_mm - fr["blade_thickness_at_pin_mm"]),
            "folded": env, "reason": " · ".join(reasons)}


# --- solids -----------------------------------------------------------------------------------------------------
def _w(s):
    return s.wrapped if hasattr(s, "wrapped") else s


class KernelFailure(RuntimeError):
    """A boolean the kernel could not complete. It is never read as an empty (clear) result."""


def _bool(op, a, *more):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    f = {"+": BRepAlgoAPI_Fuse, "-": BRepAlgoAPI_Cut, "&": BRepAlgoAPI_Common}[op]
    for b in more:
        r = f(_w(a), _w(b))
        # this binding exposes no error report: IsDone and a null result are what can be checked here; a result
        # that is silently empty is caught where it matters, in ``contact``
        if not r.IsDone() or r.Shape().IsNull():
            raise KernelFailure(f"boolean {op!r} did not complete")
        a = r.Shape()
    return a


OVERLAP_MM3 = 1e-2                         # an overlap volume above this is interference


def contact(a, b, volume_a: float | None = None):
    """Overlap volume of two solids [mm³], or None when the pose is unresolved.

    The kernel has returned an empty intersection for overlapping solids on this project (coincident skins), and it
    reports no error when it does. So an empty intersection is accepted only when a second, different operation
    agrees: cutting ``b`` out of ``a`` must leave ``a``'s volume unchanged. A failed boolean or a disagreement is
    unresolved, never clear. Solids that only touch have no common volume by either operation and are clear.
    ``volume_a``: the volume of ``a`` when the caller already has it (it does not change as ``a`` turns)."""
    try:
        v = volume(_bool("&", a, b))
        if v > OVERLAP_MM3:
            return v
        va = volume(a) if volume_a is None else volume_a
        lost = va - volume(_bool("-", a, b))
    except KernelFailure:
        return None
    if not abs(lost - v) <= max(5.0 * OVERLAP_MM3, 2e-5 * va):
        return None
    return v


def blocked(volumes) -> bool:
    """A pose is blocked when a body overlaps or the pose is unresolved."""
    return any(v is None or v > OVERLAP_MM3 for v in volumes)


def _solid(shape, what):
    """The single valid solid of a boolean result (healed if the kernel left tolerance defects)."""
    b3d = cad._b3d()
    from OCP.ShapeFix import ShapeFix_Shape
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def solids(sh):
        e, out = TopExp_Explorer(_w(sh), TopAbs_SOLID), []
        while e.More():
            out.append(b3d.Solid(TopoDS.Solid_s(e.Current())))
            e.Next()
        return out
    s = solids(shape)
    if len(s) != 1:
        raise RuntimeError(f"{what}: expected one solid, got {len(s)} ({[round(x.volume, 2) for x in s]})")
    if not s[0].is_valid():
        fx = ShapeFix_Shape(s[0].wrapped)
        fx.Perform()
        s = solids(fx.Shape())
    if len(s) != 1 or not s[0].is_valid() or not s[0].volume > 0:
        raise RuntimeError(f"{what}: invalid solid")
    return s[0]


def volume(shape) -> float:
    """Volume of a boolean result [mm³]; 0 for an empty one."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(_w(shape), p, 1e-6)
    return float(p.Mass())


def _local(b3d):
    """Primitives in the hinge frame (u, v, w)."""
    def disc(r, w0, w1):
        return b3d.Pos(0.0, 0.0, w0) * b3d.Solid.make_cylinder(r, w1 - w0)

    def box(u0, u1, v0, v1, w0, w1):
        return cad._box(b3d, u0, u1, v0, v1, w0, w1)

    def sector(r0, r1, psi0, psi1, w0, w1):
        """Annular sector between two polar angles [deg, from +u toward +v], arcs as 2° polygons."""
        k = max(2, int(math.ceil(abs(psi1 - psi0) / 2.0)) + 1)
        a = np.radians(np.linspace(psi0, psi1, k))
        pts = [(r1 * math.cos(t), r1 * math.sin(t)) for t in a] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in a[::-1]]
        return b3d.Pos(0.0, 0.0, w0) * b3d.extrude(b3d.Polygon(*pts, align=None), w1 - w0)
    return disc, box, sector


def _root_chord(d):
    r_first, c_first, hub_r = d.planform.stations[0][0], d.planform.stations[0][1], d.hub_radius_mm

    def chord(r):                                            # the placeholder root taper of ``cad.build``
        if r >= r_first:
            return None
        return c_first * (0.55 + 0.45 * (r - (hub_r - 1.5)) / (r_first - (hub_r - 1.5)))
    return chord


def build(d: PrototypeDesign, spec: ClevisSpec, stub_mm: tuple | None = None) -> dict:
    """The joint as solids. Full blade (hub to tip) by default; ``stub_mm = (inboard, outboard)`` gives the short
    specimen with flat cut ends that far beyond the knuckle. Returns the inner (clevis) and outer (tongue) bodies,
    the hub, the metal-design pin, and the frame."""
    errs = validate(d, spec)
    if errs:
        raise ValueError(" · ".join(errs))
    fr = frame(d, spec)
    # a build rule, not a law: the cheeks end just inside the fold-side edge and the tab must stay between them
    if spec.tab_radius_mm > fold_edge_distance(fr, spec) - spec.edge_clip_mm:
        raise ValueError("Dil sekmesi katlanma tarafındaki kanat kenarının (ve yanakların) dışına taşıyor.")
    b3d = cad._b3d()
    P, e1, n = fr["P"], fr["e1"], fr["n"]
    s = spec
    rj, Rt, Rw, T, tt = s.hinge_radius_mm, s.lap_radius_mm, s.wall_radius_mm, s.thickness_mm, s.tongue_mm
    slot = 0.5 * tt + s.axial_gap_mm                         # half height of the tongue's slot
    a, b = fr["to_le_mm"], fr["to_te_mm"]
    loc = b3d.Plane(origin=tuple(P), x_dir=tuple(e1), z_dir=tuple(n)).location
    disc, box, sector = _local(b3d)
    g = lambda shape: _w(shape).Moved(loc.wrapped)           # noqa: E731  hinge frame → blade frame
    hub_r, tip = d.hub_radius_mm, d.planform.tip_radius_mm
    if stub_mm is None:
        r_in, r_out = hub_r - 1.5, tip
    else:
        r_in, r_out = rj - Rw - s.root_length_mm - stub_mm[0], rj + Rw + stub_mm[1]
    blade_in = cad._loft(d, cad._radii(d, max(r_in - 2.0, hub_r - 1.5), rj + Rw + 6.0), 0.0, chord_of=_root_chord(d))
    blade_out = cad._loft(d, cad._radii(d, rj - Rw - 6.0, min(r_out + 2.0, tip)), 0.0)
    f = s.fold
    # the fold-side edge line: cheeks, tongue and root block stop just inside it (a flat for printing, and no
    # paddle beyond the blade edge)
    clip = box(-(a - s.edge_clip_mm), BIG, -BIG, BIG, -BIG, BIG) if f > 0 else box(-BIG, b - s.edge_clip_mm, -BIG, BIG, -BIG, BIG)
    far = (b - 1.0) if f > 0 else -(a - 1.0)                 # the root block's other chordwise end
    u0, u1 = (-(a - s.edge_clip_mm), far) if f > 0 else (far, b - s.edge_clip_mm)
    lap_all, tongue_layer = disc(Rw, -BIG, BIG), box(-BIG, BIG, -BIG, BIG, -0.5 * tt, 0.5 * tt)
    hole = disc(0.5 * s.hole_diameter_mm, -BIG, BIG)
    psi_t, dl = 270.0, s.tail_half_angle_deg                 # the stop tail points inboard in the open pose
    design_travel = travel_law(fold_edge_distance(fr, s), Rw)

    # outer: blade outboard of the split; inside the lap radius only its tongue layer. Inboard of the split the
    # tongue is a tab around the pin and the stop tail on a radial arm (a full disc would add mass on one side of
    # the pin and turn the centrifugal moment forward)
    tail = sector(0.5 * s.tab_radius_mm, Rt + s.tail_reach_mm, psi_t - dl, psi_t + dl, -0.5 * tt, 0.5 * tt)
    tongue = _bool("+", disc(s.tab_radius_mm, -0.5 * tt, 0.5 * tt), tail)
    outer = _bool("&", blade_out, g(box(-BIG, BIG, 0.5 * s.face_gap_mm, BIG, -BIG, BIG)))
    outer = _bool("-", outer, g(_bool("-", lap_all, tongue_layer)))
    outer = _bool("-", _bool("+", outer, g(tongue)), g(hole))

    # inner: blade inboard of the split without the lap disc; thick root block; two cheeks; slot; tail pocket
    root = box(u0, u1, -(Rw + s.root_length_mm), -0.5 * s.face_gap_mm, -0.5 * T, 0.5 * T)
    cheeks = _bool("&", disc(Rt, -0.5 * T, 0.5 * T), clip)
    lo, hi = sorted((psi_t - f * dl, psi_t + f * (dl + design_travel + 8.0)))
    pocket = sector(Rt - 0.6, Rt + s.tail_reach_mm + s.radial_gap_mm, lo - (0.0 if f > 0 else 0.6), hi + (0.6 if f > 0 else 0.0),
                    -slot, slot)
    inner = _bool("-", _bool("&", blade_in, g(box(-BIG, BIG, -BIG, -0.5 * s.face_gap_mm, -BIG, BIG))), g(lap_all))
    inner = _bool("+", inner, g(_bool("+", root, cheeks)))
    # the slot and the tail's pocket are cut from everything, the blade's own material included
    inner = _bool("-", inner, g(disc(Rw, -slot, slot)), g(pocket), g(hole))
    if stub_mm is not None:                                  # flat cut ends of the specimen
        keep = cad._box(b3d, -BIG, BIG, r_in, r_out, -BIG, BIG)
        inner, outer = _bool("&", inner, keep), _bool("&", outer, keep)
    inner, outer = _solid(inner, "clevis (inner)"), _solid(outer, "tongue (outer)")
    hub = None
    if stub_mm is None:
        hub = cad._zcyl(b3d, 0.0, 0.0, -d.hub_height_mm / 2.0, d.hub_height_mm / 2.0, hub_r)
        hub = _solid(_bool("-", hub, cad._zcyl(b3d, 0.0, 0.0, -d.hub_height_mm, d.hub_height_mm, d.hub_bore_mm / 2.0)), "hub")
    pin = _solid(g(disc(0.5 * s.pin_diameter_mm, -0.5 * T - 1.5, 0.5 * T + 1.5)), "pin")
    # smallest section of the outer body between the pin and the shoulder, measured on the solid: thin slabs across
    # the span (the tongue layer is the blade cut to the tongue thickness, thinner still near the blade edges)
    slab, cuts = 0.2, (0.5 * s.hole_diameter_mm + 0.4, 0.35 * Rw, 0.65 * Rw, Rw - 0.3)
    neck = min(volume(_bool("&", outer, g(box(-BIG, BIG, v, v + slab, -BIG, BIG)))) / slab for v in cuts)
    if not neck > 0:
        raise RuntimeError("tongue (outer): no section between the pin and the shoulder")
    meta = {"frame": fr, "design_travel_deg": design_travel, "stop_tail_psi_deg": psi_t,
            # the wall exists only beyond the slot disc, so the tail bears on (reach − radial gap); the lever is
            # taken at mid-reach (0.15 mm inside the face centre)
            "stop_lever_mm": Rt + 0.5 * s.tail_reach_mm, "stop_face_mm2": (s.tail_reach_mm - s.radial_gap_mm) * tt,
            "tail_root_width_mm": 2.0 * s.tab_radius_mm * math.sin(math.radians(dl)), "tongue_neck_mm2": float(neck),
            "stub_mm": stub_mm, "axis": b3d.Axis(tuple(P), tuple(n)), "location": loc}
    return {"design": d, "spec": s, "inner": inner, "outer": outer, "hub": hub, "pin": pin, "meta": meta}


def outer_at(joint: dict, fold_deg: float, shape=None):
    return (joint["outer"] if shape is None else shape).rotate(joint["meta"]["axis"], float(fold_deg))


def sweep(joint: dict, step_deg: float = 2.0, limit_deg: float | None = None, others: tuple = ()) -> dict:
    """Solid interference of the outer body with the inner body (and ``others``) through the fold, both directions.

    A pose is blocked when a body overlaps **or the pose is unresolved** (``contact`` returns None). The free range
    ends at the first blocked pose, and the refinement treats an unresolved pose as blocked too, so a kernel failure
    can shorten the reported range and never extend it. Unresolved poses are listed in ``failed_poses_deg``.

    The overlap just behind the open pose is the stop engaging: it is reported as the stop, not as interference,
    and only when it lies where the tail meets its wall (``stop_contact_*``)."""
    s, f = joint["spec"], joint["spec"].fold
    limit = joint["meta"]["design_travel_deg"] + 12.0 if limit_deg is None else limit_deg
    bodies = [("inner", joint["inner"])] + list(others)
    failed, v_outer = [], volume(joint["outer"])

    def at(a):
        vols = [contact(outer_at(joint, a), b, v_outer) for _, b in bodies]
        if any(v is None for v in vols):
            failed.append(float(a))
        return vols
    back = [[float(-f * a)] + at(-f * a) for a in (3.0, 2.0, 1.0)]
    opened = [0.0] + at(0.0)
    fold_rows = [[float(f * a)] + at(f * a) for a in np.arange(step_deg, limit + 1e-9, step_deg)]
    for i in range(1, len(fold_rows) - 1):                   # an empty pose between two overlapping ones
        if not blocked(fold_rows[i][1:]) and blocked(fold_rows[i - 1][1:]) and blocked(fold_rows[i + 1][1:]):
            failed.append(fold_rows[i][0])
    hit = next((i for i, r in enumerate(fold_rows) if blocked(r[1:])), None)
    clear_to = float(limit)
    if blocked(opened[1:]):
        clear_to = 0.0                                       # overlapping or unresolved when open: no free range
    elif hit is not None:                                    # refine the first blocked pose to 0.25°
        lo, hi = (fold_rows[hit - 1][0] if hit else 0.0), fold_rows[hit][0]
        while abs(hi - lo) > 0.25:
            mid = 0.5 * (lo + hi)
            if blocked(at(mid)):
                hi = mid
            else:
                lo = mid
        clear_to = abs(lo)
    where = _stop_contact(joint) if back[-1][1] is not None and back[-1][1] > 1e-3 else None
    lo_r, hi_r = s.lap_radius_mm - 1.0, s.lap_radius_mm + s.tail_reach_mm + s.radial_gap_mm + 0.2
    flank = joint["meta"]["stop_tail_psi_deg"] - f * s.tail_half_angle_deg
    at_tail = bool(where and lo_r <= where[0] <= hi_r and abs((where[1] - flank + 180.0) % 360.0 - 180.0) <= 8.0)
    return {"names": [n for n, _ in bodies], "rows": back + [opened] + fold_rows, "failed_poses_deg": sorted(set(failed)),
            "step_deg": step_deg, "open_overlap_mm3": None if any(v is None for v in opened[1:]) else float(max(opened[1:])),
            "clear_to_deg": clear_to, "first_contact_deg": None if hit is None else abs(fold_rows[hit][0]),
            "first_blocked_unresolved": bool(hit is not None and any(v is None for v in fold_rows[hit][1:])),
            "limit_checked_deg": float(limit),
            "stop_engages": bool(at_tail and all(r[1] is not None and r[1] > 1e-3 for r in back)
                                 and not any(v is not None and v > OVERLAP_MM3 for r in back for v in r[2:])),
            "stop_contact_radius_mm": where[0] if where else None, "stop_contact_psi_deg": where[1] if where else None,
            "stop_overlap_at_1deg_mm3": back[-1][1], "law_travel_deg": joint["meta"]["design_travel_deg"]}


def _stop_contact(joint: dict):
    """Where the outer body overlaps the inner body 1° behind the open pose: (radius from the pin axis [mm], polar
    angle in the hinge frame [deg]) of the overlap's centre. None when it cannot be resolved."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    fr = joint["meta"]["frame"]
    try:
        common = _bool("&", outer_at(joint, -joint["spec"].fold * 1.0), joint["inner"])
    except KernelFailure:
        return None
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(_w(common), g, 1e-6)
    if not g.Mass() > 0:
        return None
    c = g.CentreOfMass()
    r = np.array([c.X(), c.Y(), c.Z()]) - fr["P"]
    u, v = float(r @ fr["e1"]), float(r @ fr["e2"])
    return math.hypot(u, v), math.degrees(math.atan2(v, u)) % 360.0


def mass_properties(joint: dict) -> dict:
    """Printed mass properties of the two bodies, and the centrifugal load on the outer body about the pin."""
    d = joint["design"]
    return {"inner": mass.printed(joint["inner"], d), "outer": mass.printed(joint["outer"], d)}


def loads(joint: dict, rpm: float, thrust_n: float = 0.0, drag_n: float = 0.0, aero_radius_mm: float | None = None) -> dict:
    """Free body of the outer blade about the pin point at one speed (rigid, frictionless pin):

    - centrifugal field Ω²(x, y, 0) dm of its own mass (from the solid);
    - optional aerodynamic resultants on the outer blade at ``aero_radius``: thrust along +z, drag along +x
      (drag pushes the blade backward);
    - the stop reaction at the tail, tangential, at the stop lever: it exists only when the moment about n pushes
      the blade against the stop (opposite to the fold direction);
    - the pin reaction balances the rest.

    When the blade is not seated nothing balances the moment about n: ``seated`` is False and ``pin_couple_nmm``
    then still contains that unbalanced component, which a frictionless pin cannot carry.
    """
    s, fr = joint["spec"], joint["meta"]["frame"]
    P, n, e1 = fr["P"], fr["n"], fr["e1"]
    o = mass_properties(joint)["outer"]
    m = o.mass_g / 1000.0
    S = m * np.array(o.cg_mm)
    J = o.second_moments() / 1000.0
    cf = centrifugal_moment(S[:2], float(J[2, 0]), float(J[2, 1]), P, n, rpm)
    F_a, M_a = np.zeros(3), np.zeros(3)
    if thrust_n or drag_n:
        if aero_radius_mm is None:
            raise ValueError("Aerodynamic forces need their radius.")
        F_a = np.array([drag_n, 0.0, thrust_n])
        M_a = np.cross(np.array([0.0, aero_radius_mm, P[2]]) - P, F_a)
    M = cf["moment_nmm"] + M_a
    about = float(M @ n)
    seating = -s.fold * about                                 # > 0: pressed on the stop
    lever = joint["meta"]["stop_lever_mm"]
    f_stop = max(seating, 0.0) / lever
    # the tail sits inboard of the pin (−v): (−ℓ e2) × (c e1) = ℓ c n, so the reaction is c = −M_n/ℓ along e1
    F_stop = s.fold * f_stop * e1
    F_pin = -(cf["force_n"] + F_a + F_stop)
    M_pin = -(M + np.cross(-lever * np.array([0.0, 1.0, 0.0]), F_stop))
    M_pin = M_pin - (M_pin @ n) * n if seating > 0 else M_pin
    return {"rpm": rpm, "aero_included": bool(thrust_n or drag_n), "outer_mass_g": o.mass_g, "outer_cg_mm": list(o.cg_mm),
            "cf_force_n": float(np.linalg.norm(cf["force_n"])), "cf_about_axis_nmm": cf["about_axis_nmm"],
            "moment_about_axis_nmm": about, "seating_moment_nmm": seating, "seated": bool(seating > 0.0),
            "stop_force_n": f_stop, "stop_lever_mm": lever, "pin_force_n": F_pin.tolist(),
            "pin_force_inplane_n": float(np.linalg.norm(F_pin - (F_pin @ n) * n)), "pin_axial_force_n": float(F_pin @ n),
            "pin_couple_nmm": float(np.linalg.norm(M_pin)), "thrust_n": thrust_n, "drag_n": drag_n}


def strength(joint: dict, load: dict) -> list[dict]:
    """Screening estimates for the double-shear joint (hand formulas, exploratory material values; not bounds):

    - pin: double shear P/(2A); bending as a beam on the two cheeks with the tongue load spread over its width,
      M = P/2 · (t_c/2 + g + t_t/4); the pin couple adds C/arm to the shear plane force and C/2 to the moment;
    - bearing on the pin diameter: tongue P/(d·t_t), cheeks P/(2·d·t_c);
    - tongue neck: the smallest section of the outer body between the pin and the shoulder, measured on the solid;
    - tongue: the pin bears on the inboard side of its hole, where the tongue is only the tab, so the net section
      is the tab's two ligaments beside the hole and shear-out runs through the same ligament length (the tail arm
      behind the hole is not counted);
    - cheeks: net section of both, and their root where they leave the root block;
    - pin couple (thrust bending, rocking), charged in full to each of its two possible paths: through the pin, as
      an in-plane force pair on the two cheek holes over the knuckle height (bearing row); and by face contact,
      where the tongue tilts in its slot, bears on one cheek at its outboard rim and on the root block through the
      tail, and the rim force bends that cheek as a cantilever from the root block (cheek-root row);
    - stop tail: bearing on the face that meets the wall, and bending and shear where the tail leaves the tab (the
      tail is an in-plane cantilever loaded tangentially at the stop lever).

    Which path a real joint takes depends on the pin fit and the slot gap; neither is verified by a contact
    solution or a test for this load.
    """
    s, d = joint["spec"], joint["design"]
    mat = MATERIALS[d.print_model.material]
    P, C = load["pin_force_inplane_n"], load["pin_couple_nmm"]
    dp, dh, Rt = s.pin_diameter_mm, s.hole_diameter_mm, s.lap_radius_mm
    tt, tc, g = s.tongue_mm, s.cheek_mm, s.axial_gap_mm
    fr = joint["meta"]["frame"]
    edge, other = (fr["to_le_mm"], fr["to_te_mm"]) if s.fold > 0 else (fr["to_te_mm"], fr["to_le_mm"])
    width = min(Rt, edge - s.edge_clip_mm) + min(Rt, other)   # cheek width at the pin: clipped on the fold side
    arm = tt + 2.0 * g + tc                                   # between the cheek mid-planes
    pair = C / arm                                            # in-plane force pair on the cheek holes (pin path)
    face = C / (Rt + joint["meta"]["stop_lever_mm"])          # face-contact pair: cheek rim outboard, tail inboard
    meta = joint["meta"]
    w_tail = meta["tail_root_width_mm"]                       # tail width where it leaves the tab
    area_pin = math.pi * dp * dp / 4.0
    ligament = s.tab_radius_mm - dh / 2.0                     # tab material beside and behind the hole
    rows = [
        ("pin_shear", "Pim çift kesme", (P / 2.0 + pair) / area_pin, STEEL["shear_mpa"]),
        ("pin_bending", "Pim eğilmesi (çatal kirişi)",
         32.0 * ((P / 2.0) * (tc / 2.0 + g + tt / 4.0) + C / 2.0) / (math.pi * dp ** 3), STEEL["bending_mpa"]),
        ("bearing_tongue", "Yatak basıncı (dil)", P / (dp * tt), mat["bearing_mpa"]),
        ("bearing_cheeks", "Yatak basıncı (iki yanak + pim çifti)", P / (2.0 * dp * tc) + pair / (dp * tc), mat["bearing_mpa"]),
        ("neck_tongue", "Dil boynu (pim ile omuz arası en küçük kesit)", P / meta["tongue_neck_mm2"], mat["tensile_xy_mpa"]),
        ("net_tongue", "Net kesit (dil tablası, deliğin iki yanı)", P / (2.0 * ligament * tt), mat["tensile_xy_mpa"]),
        ("shear_out_tongue", "Kenar yırtılması (dil tablası)", P / (2.0 * ligament * tt), mat["shear_mpa"]),
        ("net_cheeks", "Net kesit (iki yanak)", P / (2.0 * (width - dh) * tc), mat["tensile_xy_mpa"]),
        ("cheek_root", "Yanak kökü (çekme + yüz temasıyla eğilme)",
         P / (2.0 * width * tc) + 6.0 * face * (Rt + s.wall_radius_mm) / (width * tc * tc), mat["tensile_xy_mpa"]),
        ("stop_face", "Stop yüzü basıncı", load["stop_force_n"] / meta["stop_face_mm2"], mat["compressive_mpa"]),
        ("stop_tail_bending", "Stop kuyruğu kök eğilmesi",
         6.0 * load["stop_force_n"] * (meta["stop_lever_mm"] - s.tab_radius_mm) / (tt * w_tail * w_tail), mat["tensile_xy_mpa"]),
        ("stop_tail_root", "Stop kuyruğu kök kesmesi", load["stop_force_n"] / (w_tail * tt), mat["shear_mpa"]),
    ]
    sf, out = d.operating.safety_factor, []
    for key, label, sigma, allow in rows:
        limit = None
        if sigma > 0 and not load["aero_included"]:
            limit = load["rpm"] * math.sqrt(allow / (sf * sigma))
        out.append({"key": key, "label": label, "stress_mpa": sigma, "allowable_mpa": allow,
                    "margin": allow / (sf * sigma) - 1.0 if sigma > 0 else None, "rpm_screening": limit})
    return out


def play(spec: ClevisSpec) -> dict:
    """Geometric play from the gaps alone: axial float, rocking of the tongue between the cheeks, radial float.
    The tongue cannot tilt further than its faces allow, whatever the pin fit: the rocking is the slot gap over the
    lap radius. It is a single figure for both axes; the tail (longer arm) bounds it slightly lower about the chord
    axis and the narrower chord-wise width slightly higher about the span axis. The cheeks' own bending under load
    comes on top and is not play."""
    return {"axial_float_mm": 2.0 * spec.axial_gap_mm,
            "rocking_deg": math.degrees(2.0 * spec.axial_gap_mm / (2.0 * spec.lap_radius_mm)),
            "radial_float_mm": 0.5 * spec.hole_clearance_mm,
            "basis": "yalnız boşluklardan (yuva boşluğu / dil çapı); pim–delik uyumu ölçülmedi"}


def with_spec(spec: ClevisSpec, **changes) -> ClevisSpec:
    return replace(spec, **changes)


def others(joint: dict) -> tuple:
    """The rest of a two-blade rotor for the fold sweep: the hub and the opposite inner blade."""
    b3d = cad._b3d()
    out = []
    if joint["hub"] is not None:
        out.append(("hub", joint["hub"]))
    out.append(("opposite inner blade", joint["inner"].rotate(b3d.Axis.Z, 180.0)))
    return tuple(out)


def outer_played(joint: dict, tilt: tuple = (0.0, 0.0), shift_w_mm: float = 0.0, shape=None):
    """The outer body (or ``shape``) with the joint's play taken up, before folding: rocked about the hinge-frame u
    and v axes [deg] and moved along the pin."""
    b3d = cad._b3d()
    fr = joint["meta"]["frame"]
    P = tuple(fr["P"])
    o = joint["outer"] if shape is None else shape
    if tilt[0]:
        o = o.rotate(b3d.Axis(P, tuple(fr["e1"])), tilt[0])
    if tilt[1]:
        o = o.rotate(b3d.Axis(P, tuple(fr["e2"])), tilt[1])
    if shift_w_mm:
        o = o.translate(b3d.Vector(*(shift_w_mm * fr["n"])))
    return o


def body_clearance(joint: dict, fold_deg: float, tilt: tuple = (0.0, 0.0), shift_w_mm: float = 0.0) -> dict:
    """Smallest distance between the two blade bodies **outside the joint** at one fold angle, and where it is. The
    joint is everything within the stop tail's reach of the pin (its gaps are designed gaps, not body clearance).
    ``tilt`` and ``shift_w`` are the joint's play (``outer_played``).

    The fold closes at the wall radius, inside the excluded cylinder, so this distance says nothing about the fold
    limit: ``play_limit`` does that."""
    b3d = cad._b3d()
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    s = joint["spec"]
    core = joint["meta"]["location"].wrapped
    r_joint = s.lap_radius_mm + s.tail_reach_mm + s.radial_gap_mm + 0.5
    cyl = (b3d.Pos(0.0, 0.0, -BIG) * b3d.Solid.make_cylinder(r_joint, 2 * BIG)).wrapped.Moved(core)
    o = outer_played(joint, tilt, shift_w_mm).rotate(joint["meta"]["axis"], float(fold_deg))
    unresolved = {"fold_deg": float(fold_deg), "distance_mm": None, "at_mm": None, "overlap_mm3": None,
                  "outside_radius_mm": r_joint}             # unresolved, not clear
    try:
        a, b = _bool("-", o, cyl), _bool("-", joint["inner"], cyl)
        overlap = volume(_bool("&", a, b))
    except KernelFailure:
        return unresolved
    x = BRepExtrema_DistShapeShape(a, b)
    if not x.IsDone() or x.NbSolution() < 1:
        return unresolved
    p = x.PointOnShape1(1)
    return {"fold_deg": float(fold_deg), "distance_mm": float(x.Value()), "at_mm": [p.X(), p.Y(), p.Z()],
            "overlap_mm3": overlap, "outside_radius_mm": r_joint}


def blade_only(joint: dict):
    """The outer body without its tongue features (the tongue layer inside the wall radius, the tab, the stop tail).
    What is left is the full-thickness blade whose edge closes the fold. The tongue's gaps to the cheeks are the
    gaps the play takes up, so with play applied they are contact by definition, not interference."""
    b3d = cad._b3d()
    s = joint["spec"]
    disc, _, sector = _local(b3d)
    h = 0.5 * s.tongue_mm + 0.01
    psi, dl = joint["meta"]["stop_tail_psi_deg"], s.tail_half_angle_deg + 0.5
    cut = _bool("+", disc(s.wall_radius_mm - 0.01, -h, h),
                sector(0.5 * s.tab_radius_mm, s.lap_radius_mm + s.tail_reach_mm + 0.01, psi - dl, psi + dl, -h, h))
    return _solid(_bool("-", joint["outer"], _w(cut).Moved(joint["meta"]["location"].wrapped)), "blade body (outer)")


def play_limit(joint: dict, clear_to_deg: float, cases: dict, step_deg: float = 0.5, back_deg: float = 8.0) -> dict:
    """Free fold with the joint's play taken up. For each case (name → (tilt, shift)) the blade bodies
    (``blade_only``) are checked against the whole inner body from the nominal limit downward, in ``step_deg``
    steps: the first pose that is neither overlapping nor unresolved is that case's limit (None: still blocked
    ``back_deg`` below the nominal limit)."""
    f, bare, out = joint["spec"].fold, blade_only(joint), {}
    v_bare = volume(bare)
    for name, (tilt, shift) in cases.items():
        played = outer_played(joint, tilt, shift, shape=bare)
        rows, clear, a = [], None, float(clear_to_deg)
        while a >= clear_to_deg - back_deg - 1e-9 and a > 0.0:
            v = contact(outer_at(joint, f * a, played), joint["inner"], v_bare)
            rows.append([a, v])
            if not blocked([v]):
                clear = a
                break
            a -= step_deg
        out[name] = {"clear_to_deg": clear, "rows": rows}
    return out


SPECIMEN_STUB_MM = (12.0, 14.0)            # blade kept inboard of the root block and outboard of the shoulder
CLAMP_MM = 20.0                            # clamp block on the clevis part
TAB_MM = (12.0, 15.0, 3.0)                 # load tab on the tongue part: width, length, thickness
TAB_HOLE_MM = 3.2


def specimen(d: PrototypeDesign, spec: ClevisSpec) -> dict:
    """The short test joint with its fixtures, as two printable parts.

    - Clevis part: the knuckle, 12 mm of blade inboard of the root block, and a clamp block on the cut end with a
      Ø3.2 hole for a tension pull. It is cut flat just inside the fold-side edge line, so it prints standing on
      that face: the slot is then vertical and needs no support, and the layers run along the span.
    - Tongue part: the tongue, 14 mm of blade outboard of the shoulder, and a load tab with a Ø3.2 hole on the span
      line through the pin. It is cut flat at the tongue's lower face, so it prints flat without support.

    Neither cut touches the cheeks, the tongue, the stop or the hole. The fixtures sit on the cut ends, away from
    the knuckle, so they do not brace it or limit the fold."""
    b3d = cad._b3d()
    j = build(d, spec, stub_mm=SPECIMEN_STUB_MM)
    s, fr = spec, j["meta"]["frame"]
    disc, box, _ = _local(b3d)
    g = lambda shape: _w(shape).Moved(j["meta"]["location"].wrapped)            # noqa: E731
    a, b, T, tt, Rw = fr["to_le_mm"], fr["to_te_mm"], s.thickness_mm, s.tongue_mm, s.wall_radius_mm
    v_in, v_out = -(Rw + s.root_length_mm + SPECIMEN_STUB_MM[0]), Rw + SPECIMEN_STUB_MM[1]
    edge = -(a - s.edge_clip_mm) if s.fold > 0 else (b - s.edge_clip_mm)
    u0, u1 = sorted((edge, (b - 1.0) if s.fold > 0 else -(a - 1.0)))
    clamp = _bool("-", box(u0, u1, v_in - CLAMP_MM, v_in, -0.5 * T, 0.5 * T),
                  (b3d.Pos(0.5 * (u0 + u1), v_in - 0.5 * CLAMP_MM, -BIG) * b3d.Solid.make_cylinder(0.5 * TAB_HOLE_MM, 2 * BIG)))
    base = box(edge, BIG, -BIG, BIG, -BIG, BIG) if s.fold > 0 else box(-BIG, edge, -BIG, BIG, -BIG, BIG)
    inner = _solid(_bool("&", _bool("+", j["inner"], g(clamp)), g(base)), "clevis specimen")
    w, length, t = TAB_MM
    lever = v_out + 0.5 * length
    tab = _bool("-", box(-0.5 * w, 0.5 * w, v_out - 1.0, v_out + length, -0.5 * tt, -0.5 * tt + t),
                (b3d.Pos(0.0, lever, -BIG) * b3d.Solid.make_cylinder(0.5 * TAB_HOLE_MM, 2 * BIG)))
    floor = box(-BIG, BIG, -BIG, BIG, -0.5 * tt, BIG)
    outer = _solid(_bool("&", _bool("+", j["outer"], g(tab)), g(floor)), "tongue specimen")
    meta = {**j["meta"], "tab_lever_mm": float(lever), "clamp_hole_to_pin_mm": float(-(v_in - 0.5 * CLAMP_MM)),
            "print_base": "fold-side edge face (clevis), tongue lower face (tongue)", "edge_u_mm": float(edge)}
    return {**j, "inner": inner, "outer": outer, "meta": meta}


def print_oriented(sp: dict) -> tuple:
    """The two specimen parts in their print frames (z up, on the bed, x, y ≥ 0): the clevis standing on its
    fold-side edge face, the tongue lying on its lower tongue face."""
    b3d = cad._b3d()
    s, fr = sp["spec"], sp["meta"]["frame"]
    back = sp["meta"]["location"].inverse()                 # blade frame → hinge frame (u, v, w)
    inner, outer = back * sp["inner"], back * sp["outer"]
    # clevis: the edge face (normal ∓u) down: rotate about v so that −u (forward fold) or +u becomes −z
    inner = inner.rotate(b3d.Axis.Y, -90.0 if s.fold > 0 else 90.0)
    out = []
    for shape in (inner, outer):
        bb = shape.bounding_box()
        out.append(shape.translate(b3d.Vector(-bb.min.X, -bb.min.Y, -bb.min.Z)))
    return tuple(out)


REFERENCE_PARAMS = {"planform.twist_scale": 0.86}        # the 13x5.5-class blade without hinge-zone reshaping


def reference_design(root) -> PrototypeDesign:
    """The blade the clevis joint is developed on: the 13x5.5-class planform, unshaped at the hinge."""
    from . import explore
    from .design import default_design, with_changes
    return with_changes(explore.candidate_design(default_design(root), root, REFERENCE_PARAMS), name="13in-ref")
