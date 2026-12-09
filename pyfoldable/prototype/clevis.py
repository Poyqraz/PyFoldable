"""Clevis/tongue hinge on the reference blade: the independent engineer's concept (``FoldableTest.f3d``) developed
into a parametric joint. One blade plane (no axial offset): the inner blade carries two cheeks, the outer blade a
tongue between them, on one pin.

Frame and signs (the repository's blade frame): hub axis z (thrust +z), blade along +y, leading edge at −x; the
rotor turns counter-clockwise seen from +z, so the leading edge leads. Fold angle θ about the pin axis **n**
(right-handed): **θ > 0 is forward** (tip toward the leading edge), **θ < 0 is backward**. θ = 0 is the open pose.

Hinge frame at the pin point P: u along the chord toward the trailing edge, v along the span outboard, w along n.
``axis = "chord_normal"`` tilts n about the span axis by the section twist at the hinge, so the joint's layers lie
in the local chord plane of the thin, pitched blade; ``"shaft"`` keeps n parallel to the rotor axis (the engineer's
file). The centrifugal field is Ω²(x, y, 0) dm. Its span-wise part has no component along n. Its chord-wise part
does when the axis is tilted: about m·Ω²·x_cg·n_x along the pin (1.9 N for CT1 at 6000 rpm), reported by ``loads``
as ``pin_axial_force_n``. It is not a shear load on the pin: it reaches the clevis through a tongue face on a cheek
(after the axial gap closes) or through friction on the pin.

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
    axis: str = "chord_normal"            # "chord_normal" | "shaft" | "blade_normal" (see ``frame``)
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
    tail_root_fillet_mm: float = 0.0      # radius where the tail's flanks leave the tab circle (0: a sharp re-entrant corner, as issued)
    # "plates" (CT1): flat cheeks and a root block that stand proud of the blade. "blended": the blade section is
    # thickened smoothly around the joint and the cheeks and the root are cut from it, so nothing stands proud of
    # that (modified) surface. The fields below shape the thickened zone and are used by "blended" only.
    skin: str = "plates"
    zone_in_mm: float = 16.0              # blend length inboard of the root, back to the reference section
    zone_out_mm: float = 10.0             # blend length outboard of the wall radius
    rim_cheek_mm: float = 0.8             # cheek thickness on the pin's chord line at the outboard rim
    cheek_min_mm: float = 0.4             # cheeks are cut off where they would be thinner (one extrusion width)
    # blended only: the flat seats of the pin's head and retainer on the two knuckle faces. As issued: spot faces of 5 mm
    # radius, which only exist where the skin stands proud of the knuckle plane. ``seat_land`` also fills the cheek up to
    # that plane where the skin lies below it (the thin side of the section), so the seat is a whole ring.
    seat_radius_mm: float = 5.0
    seat_land: bool = False
    seat_cove_mm: float = 1.0             # with a seat land: radius of the concave transition from the seat ring up to the skin
    # chamfer at the pin hole's entries on the slot side of both cheeks and on both tongue faces (0: sharp rims, as issued):
    # a tilted pin then bears on the bore, not on a rim. It shortens the straight bearing by the chamfer on each of those faces
    hole_relief_mm: float = 0.0
    # law of the spanwise thickness blends: "cosine" (slope-continuous, as issued), "quintic" (curvature-continuous too; both ease
    # from station to station with zero slope at each, which leaves a ripple past the hole) or "envelope" (the pin's station is
    # raised onto the line between the root's and the past-the-hole station's scales, and one shape-preserving, curvature-continuous
    # curve runs through the stations: no plateau except at the peak, zero slope and curvature where the zone meets the blade)
    blend: str = "cosine"
    # the outer blade's fold-side shoulder corner is cut back by this polar angle about the pin and the tail's pocket runs as much
    # further (0: as issued). The fold gains that much only where the corner itself is what meets the inner blade: on a thick
    # section the first contact can lie further along the shoulder, and the cut gains nothing until it reaches that point
    fold_relief_deg: float = 0.0
    # radius of an annular land around the pin hole on the slot side of both cheeks; outside it the cheek face is set back by
    # FACE_LAND_RELIEF_MM, so the tongue is guided and rubs on the lands only (0: the whole face, as issued)
    face_land_mm: float = 0.0
    # how the outer blade's loft treats the tip. "grid" (as issued): evenly spaced sections to the tip radius; where the planform's
    # stations end before the tip the last sections are identical and the spline loft rings around them. "stations": outboard of
    # TIP_ZONE the loft takes the planform's own stations, ends on the last one, and a held end section is continued as a prism
    tip_loft: str = "grid"
    # a deliberate folded-position stop at this fold angle [deg] (0: none; the fold then ends where the two blades' fold-side
    # corners meet beyond the wall circle, on their skins). The outer blade's shoulder corner is cut by a plane parallel to the
    # pin axis: the inner blade's fold-side outline at the stop pose, set off by FOLD_STOP_CLEAR_MM. Only the part of the outer
    # blade that lies on the inner blade's side of that plane goes, so the cut is bounded by the two outlines themselves.
    fold_stop_deg: float = 0.0
    # span of radius of the pad left standing on that plane, from FOLD_STOP_PAD_FROM_MM outside the wall radius (the plane is
    # oblique to the radius, so the pad is longer along it: ``meta["fold_stop"]["pad_along_the_face_mm"]``); it meets a facet of
    # FOLD_STOP_FACET_MM cut on the inner blade's nose at the stop angle (0: no pad and no facet: a relief without a stop)
    fold_stop_pad_mm: float = 2.5
    # radius of a cylinder along the pin through the bite's inboard end, where its plane leaves the tongue's rim: that end is a
    # sharp inside corner through the tongue's layer (the bite also cuts the layer between the lap and the wall radius), and the
    # contact solutions put the tongue's governing tension at it. Removal only, from the outer blade only (0: sharp, as issued)
    fold_stop_root_mm: float = 0.0
    # each cheek kept wherever the thickened section leaves at least this [mm] under (or over) the slot, beyond the band in which
    # both cheeks exist (0: that band only, as issued; beside it, inside the wall radius, the blade is then open through its
    # thickness even where one cheek alone would be thick). Fixed material outside the slot's layer: nothing sweeps there.
    # Read on sections 2 mm apart and joined by straight lines; within a millimetre of a blade edge it runs out with the section
    cheek_fill_mm: float = 0.0
    # the tongue's layer inboard of the split filled inside the lap radius wherever a cheek is missing over or under it, kept
    # where the layer is at least this thick [mm] inside the section (0: the tab and the stop tail only, as issued). It turns
    # with the outer blade inside the slot; it is mass inboard of the pin and changes the moment that seats the blade
    tongue_fill_mm: float = 0.0
    # with a tongue fill: the fill also takes the pocket's ring beside the stop tail's free flank (the tail's own path, empty when
    # the blade is deployed), and it is raised from the tongue's layer to the blade's skin wherever no cheek lies over (or under)
    # it on its whole way through the fold. There the moving fill is the deployed surface: no recess is left over it
    tongue_fill_flush: bool = False

    @property
    def thickness_mm(self):               # the knuckle: tongue + two gaps + two cheeks
        return self.tongue_mm + 2.0 * (self.axial_gap_mm + self.cheek_mm)

    @property
    def wall_radius_mm(self):
        return self.lap_radius_mm + self.radial_gap_mm

    @property
    def hole_diameter_mm(self):
        return self.pin_diameter_mm + self.hole_clearance_mm


BLEND_FIELDS = ("skin", "zone_in_mm", "zone_out_mm", "rim_cheek_mm", "cheek_min_mm")
SEAT_RADIUS_MM = 5.0                       # spot faces for the pin head (Ø8) and the clip on a blended knuckle
SEAT_COVE_MM = 1.0                         # with a seat land: radius of the concave transition from the seat ring up to the skin
FACE_LAND_RELIEF_MM = 0.15                 # with face lands: how far the cheek's slot face is set back outside the land
FOLD_RELIEF_MAX_DEG = 15.0                 # the shoulder corner's cut stays a corner
TIP_LOFTS = ("grid", "stations")
FOLD_STOP_PAD_MM = 2.5                     # default span of radius the stop pad covers (longer along the bite's face, which is oblique)
FOLD_STOP_CLEAR_MM = 0.5                   # normal distance of the bite's face from the inner blade's outline at the stop pose
FOLD_STOP_FACET_MM = 0.3                   # depth of the facet on the inner blade's nose that the pad lands on
FOLD_STOP_PAD_FROM_MM = 0.6                # the pad begins this far outside the wall radius
FOLD_STOP_FACET_MARGIN_MM = 1.0            # the facet runs this far beyond the pad at either end (the inner blade's own edges may end it sooner)
FOLD_STOP_ROOT_MM = (0.5, 1.2)             # bounds of fold_stop_root_mm: above an extrusion width; below the pad's start along the bite's face
FOLD_STOP_MAX_ARC_DEG = 25.0               # the bite may take this much of the shoulder's arc at most: beyond it is not a corner
TONGUE_FILL_JOIN_MM3 = 0.5                 # a piece of the tongue's fill counts as joined to the tongue from this common volume
TONGUE_FILL_ARM_MM = 6.0                   # width of the arm a detached piece of the tongue's fill hangs on (in the tongue's layer, between the cheeks)
FILL_MIN_MM, FILL_MAX_MM = 0.4, 2.0         # bounds of cheek_fill_mm and tongue_fill_mm: an extrusion width to a knuckle's cheek
FOLD_STOP_MAX_REACH_MM = 8.0               # and may reach this far outside the wall radius at most (measured on the cut body)
TIP_ZONE = 0.97                            # share of the tip radius outboard of which a "stations" loft takes the planform's stations


def identity(d: PrototypeDesign, spec: ClevisSpec) -> str:
    """Joint identity: the blade the joint is cut from (planform, print model) and the joint."""
    joint = asdict(spec)
    if spec.skin == "plates":                                # fields added after CT1: left out, so CT1 keeps its identity
        joint = {k: v for k, v in joint.items() if k not in BLEND_FIELDS}
    if not joint.get("tail_root_fillet_mm"):                 # field added after the issued kits: left out when unused
        joint.pop("tail_root_fillet_mm", None)
    if joint.get("seat_radius_mm") == SEAT_RADIUS_MM and not joint.get("seat_land"):     # likewise: the issued seats
        joint.pop("seat_radius_mm", None)
        joint.pop("seat_land", None)
    # fields of 2026-12-05, left out at the values every earlier joint was built with (a land's cove was 1 mm from the start)
    for k, v in (("seat_cove_mm", SEAT_COVE_MM), ("hole_relief_mm", 0.0), ("blend", "cosine"), ("fold_relief_deg", 0.0), ("face_land_mm", 0.0),
                 ("tip_loft", "grid"), ("fold_stop_deg", 0.0), ("fold_stop_pad_mm", FOLD_STOP_PAD_MM), ("cheek_fill_mm", 0.0), ("tongue_fill_mm", 0.0), ("tongue_fill_flush", False),
                 ("fold_stop_root_mm", 0.0)):
        if (joint.get(k) == v or (k == "seat_cove_mm" and not joint.get("seat_land"))          # without a land there is no cove to name
                or (k == "fold_stop_pad_mm" and not spec.fold_stop_deg)):                         # and without a stop no pad
            joint.pop(k, None)
    planform = asdict(d.planform)
    if not planform["sections"]:                             # field added after the issued kits: left out when unused
        del planform["sections"]
    key = {"kind": KIT_SCHEMA, "planform": planform, "print": asdict(d.print_model),
           "hub": [d.hub_radius_mm, d.hub_height_mm, d.hub_bore_mm], "spec": joint}
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()


def validate(d: PrototypeDesign, spec: ClevisSpec) -> list[str]:
    errs = []
    if spec.axis not in ("chord_normal", "shaft", "blade_normal"):
        errs.append("axis: 'chord_normal', 'shaft' veya 'blade_normal' olmalı.")
    if spec.fold not in (1, -1):
        errs.append("fold: +1 (ileri) veya −1 (geri) olmalı.")
    if not 0.0 <= spec.tail_root_fillet_mm <= 0.3 * spec.tab_radius_mm:
        errs.append("tail_root_fillet_mm: 0 ile sekme yarıçapının 0,3 katı arasında olmalı.")
    if spec.skin not in ("plates", "blended"):
        errs.append("skin: 'plates' veya 'blended' olmalı.")
    if not (math.isfinite(spec.seat_radius_mm) and 0.5 * spec.hole_diameter_mm + 0.5 <= spec.seat_radius_mm <= spec.tab_radius_mm):
        errs.append("seat_radius_mm: pim deliğinin en az 0,5 mm dışında ve sekme yarıçapının içinde olmalı.")
    if spec.blend not in ("cosine", "quintic", "envelope"):
        errs.append("blend: 'cosine', 'quintic' veya 'envelope' olmalı.")
    elif spec.blend == "envelope" and spec.skin == "blended" and min(spec.zone_in_mm, spec.zone_out_mm) > 0:     # a zone without length is named below
        try:                                                 # the curve may not dip under the blade or rise above its own stations
            scale_of, pts = zone_scale(d, spec)
            ks = [scale_of(spec.hinge_radius_mm + v) for v in np.linspace(pts[0][0], pts[-1][0], 801)]
            if min(ks) < 1.0 - 1e-9 or max(ks) > max(k for _, k in pts) + 1e-6:
                errs.append("blend 'envelope': eğri istasyonlar arasında kanadın altına iniyor ya da istasyonların üstüne çıkıyor.")
        except (ValueError, RuntimeError) as exc:
            errs.append(f"blend 'envelope' kurulamadı: {exc}")
    # the cut is the wedge beyond the wall circle between two rays from the pin: past a few degrees it is no longer a corner but a
    # strip along the blade's fold-side edge
    if not (math.isfinite(spec.fold_relief_deg) and 0.0 <= spec.fold_relief_deg <= FOLD_RELIEF_MAX_DEG):
        errs.append(f"fold_relief_deg: 0 ile {FOLD_RELIEF_MAX_DEG:g} derece arasında olmalı.")
    if not (math.isfinite(spec.face_land_mm) and (spec.face_land_mm == 0.0 or
                                                   0.5 * spec.hole_diameter_mm + 1.0 <= spec.face_land_mm <= spec.lap_radius_mm - 2.0)):
        errs.append("face_land_mm: 0 ya da delik yarıçapı + 1 mm ile bindirme yarıçapı - 2 mm arasında olmalı.")
    if spec.tip_loft not in TIP_LOFTS:
        errs.append("tip_loft: 'grid' veya 'stations' olmalı.")
    if not (math.isfinite(spec.fold_stop_deg) and (spec.fold_stop_deg == 0.0 or 60.0 <= spec.fold_stop_deg <= 150.0)):
        errs.append("fold_stop_deg: 0 ya da 60 ile 150 derece arasında olmalı.")
    if not (math.isfinite(spec.fold_stop_pad_mm) and (spec.fold_stop_pad_mm == 0.0 or 1.0 <= spec.fold_stop_pad_mm <= 6.0)):
        errs.append("fold_stop_pad_mm: 0 (pabuçsuz) ya da 1 ile 6 mm arasında olmalı.")
    for k in ("cheek_fill_mm", "tongue_fill_mm"):
        x = getattr(spec, k)
        if not (math.isfinite(x) and (x == 0.0 or FILL_MIN_MM <= x <= FILL_MAX_MM)):
            errs.append(f"{k}: 0 ya da {FILL_MIN_MM:g} ile {FILL_MAX_MM:g} mm arasında olmalı.")
        elif x and spec.skin != "blended":
            errs.append(f"{k}: yalnız kalınlaştırılmış kesitli (blended) mafsalda kuruludur.")
    if spec.tongue_fill_flush and not spec.tongue_fill_mm:
        errs.append("tongue_fill_flush: yalnız tongue_fill_mm ile birlikte verilir.")
    if not (math.isfinite(spec.fold_stop_root_mm) and (spec.fold_stop_root_mm == 0.0 or FOLD_STOP_ROOT_MM[0] <= spec.fold_stop_root_mm <= FOLD_STOP_ROOT_MM[1])):
        errs.append(f"fold_stop_root_mm: 0 ya da {FOLD_STOP_ROOT_MM[0]:g} ile {FOLD_STOP_ROOT_MM[1]:g} mm arasında olmalı.")
    elif spec.fold_stop_root_mm and not spec.fold_stop_deg:
        errs.append("fold_stop_root_mm: yalnız fold_stop_deg ile birlikte verilir.")
    if spec.fold_stop_deg and spec.fold_relief_deg:
        errs.append("fold_stop_deg ile fold_relief_deg birlikte verilemez: katlanma ucunu biri belirler.")
    if spec.fold_stop_deg and spec.fold < 0:
        errs.append("fold_stop_deg yalnız öne katlanan mafsal için kuruludur (geriye katlanan kurulmadı).")
    if not (math.isfinite(spec.seat_cove_mm) and 0.0 < spec.seat_cove_mm <= 3.0):
        errs.append("seat_cove_mm: 0 ile 3 mm arasında olmalı.")
    # the tongue is eased on both faces, a cheek on one: each keeps at least half its thickness as straight bore
    if not (math.isfinite(spec.hole_relief_mm) and 0.0 <= spec.hole_relief_mm <= min(0.25 * spec.tongue_mm, 0.5 * spec.cheek_mm)):
        errs.append("hole_relief_mm: 0 ile dil kalınlığının dörtte biri ve yanak kalınlığının yarısından küçüğü arasında olmalı.")
    for k in ("zone_in_mm", "zone_out_mm", "rim_cheek_mm", "cheek_min_mm"):
        if not (math.isfinite(getattr(spec, k)) and getattr(spec, k) > 0):
            errs.append(f"{k} pozitif olmalı.")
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
def _mid_surface_point(d: PrototypeDesign, radius_mm: float, chord_fraction: float) -> np.ndarray:
    """The blade's mid-thickness point at one radius and chord fraction (blade frame)."""
    chord, twist = d.section(radius_mm)
    sec = cad.section_points(d, radius_mm)
    m = len(sec) // 2
    qx, _ = cad.quarter_chord(d, radius_mm)
    # shortcut: the chord fraction is projected (x cos twist) while ``frame`` places the pin at qx + pin_x_mm, so the slope
    # line of a blade_normal pin is taken a fraction of a millimetre off the pin; unify when no stored record depends on it
    x = qx + (chord_fraction - 0.25) * chord * math.cos(math.radians(twist))
    zu = float(np.interp(x, sec[:m + 1, 0][::-1], sec[:m + 1, 2][::-1]))
    zl = float(np.interp(x, sec[m:, 0], sec[m:, 2]))
    return np.array([x, radius_mm, 0.5 * (zu + zl)])


def frame(d: PrototypeDesign, spec: ClevisSpec) -> dict:
    """Pin point, hinge axes and the distances from the pin to the two blade edges, in the hinge plane.

    ``axis``: "shaft" keeps the pin parallel to the rotor axis; "chord_normal" tilts it about the span axis by the
    section twist, with the span axis e2 radial; "blade_normal" also turns e2 along the blade's own mid-surface at
    the pin's chord place, so the pin is normal to the blade there. A blade whose mid-surface climbs or droops along
    the span (rake) then needs no extra thickness to hold a flat knuckle; on a blade without rake it equals
    "chord_normal" up to the drift of the twisted section."""
    rj = spec.hinge_radius_mm
    chord, twist = d.section(rj)
    alpha = math.radians(twist) if spec.axis in ("chord_normal", "blade_normal") else 0.0
    e1 = np.array([math.cos(alpha), 0.0, -math.sin(alpha)])
    e2 = np.array([0.0, 1.0, 0.0])
    n = np.array([math.sin(alpha), 0.0, math.cos(alpha)])
    sec = cad.section_points(d, rj)
    m = len(sec) // 2                                        # Selig order: upper TE→LE, then lower LE→TE
    pin_x = cad.quarter_chord(d, rj)[0] + spec.pin_x_mm      # from the quarter chord, wherever the section is stacked
    zu = float(np.interp(pin_x, sec[:m + 1, 0][::-1], sec[:m + 1, 2][::-1]))
    zl = float(np.interp(pin_x, sec[m:, 0], sec[m:, 2]))
    if not sec[:, 0].min() < pin_x < sec[:, 0].max():
        raise ValueError("The pin lies outside the blade section.")
    P = np.array([pin_x, rj, 0.5 * (zu + zl)])
    if spec.axis == "blade_normal":
        xi, dr = 0.25 + spec.pin_x_mm / chord, 0.5 * spec.lap_radius_mm
        t = _mid_surface_point(d, rj + dr, xi) - _mid_surface_point(d, rj - dr, xi)
        e2 = t - (t @ e1) * e1
        e2 = e2 / np.linalg.norm(e2)
        n = np.cross(e1, e2)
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


# --- blended skin: a locally thickened section ---------------------------------------------------------------------
def zone_scale(d: PrototypeDesign, spec: ClevisSpec, fr: dict | None = None):
    """Thickness scale of the blade section against the radius for the blended skin, and its control points
    [(v from the hinge radius, scale)]. The section is as thick as the knuckle from the root to just past the hole,
    thins to slot + rim cheek at the wall radius (so the cheek rim and the outer blade's shoulder share one surface)
    and returns to the reference section over the two blend lengths. Cosine blends: no step, no kink. The root, the
    pin and the station just past the hole each get the scale they need (the twisted section's middle drifts off the
    flat hinge plane along the span, so they differ a little)."""
    fr = frame(d, spec) if fr is None else fr
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm

    def need(v, half):
        """Scale that leaves ``half`` of section on the thinner side of the hinge plane at the pin's chord line."""
        sec = scaled_section(d, spec.hinge_radius_mm + v) - fr["P"]
        u, w = sec @ fr["e1"], sec @ fr["n"]
        m = len(sec) // 2
        up, lo = float(np.interp(0.0, u[:m + 1][::-1], w[:m + 1][::-1])), float(np.interp(0.0, u[m:], w[m:]))
        return max(1.0, (half + abs(0.5 * (up + lo))) / (0.5 * (up - lo)))    # the section's middle drifts off the plane
    Rw_ = spec.wall_radius_mm
    # each station gets the scale it needs and no more: the section's drag rises steeply with its thickness
    stations = (-(Rw_ + 2.0), 0.0, 0.5 * spec.hole_diameter_mm + 3.0)
    full = [(v, need(v, 0.5 * spec.thickness_mm)) for v in stations]
    k_rim = min(full[-1][1], need(Rw_, slot + spec.rim_cheek_mm))
    Rw = spec.wall_radius_mm
    pts = [(-(Rw + 2.0 + spec.zone_in_mm), 1.0), *full, (Rw, k_rim), (Rw + spec.zone_out_mm, 1.0)]

    slopes = None
    if spec.blend == "envelope":
        # the pin's station on the line from the root's to the past-the-hole station (never below its own need): the three knuckle
        # stations then lie on one ramp instead of two eased steps
        (v_r, k_r), (v_p, k_p), (v_h, k_h) = full
        pts[2] = (v_p, max(k_p, k_r + (k_h - k_r) * (v_p - v_r) / (v_h - v_r)))
        # slopes at the stations by the shape-preserving (harmonic mean) rule: zero at the two ends and at a peak, so the curve
        # neither overshoots a station nor flattens at one that is not a peak
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        h = [b - a for a, b in zip(xs, xs[1:])]
        dl = [(b - a) / w for a, b, w in zip(ys, ys[1:], h)]
        slopes = [0.0] * len(pts)
        for i in range(1, len(pts) - 1):
            if dl[i - 1] * dl[i] > 0.0:
                w1, w2 = 2.0 * h[i] + h[i - 1], h[i] + 2.0 * h[i - 1]
                slopes[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])

    def scale(r):
        v = r - spec.hinge_radius_mm
        if v <= pts[0][0] or v >= pts[-1][0]:
            return 1.0
        if slopes is not None:                               # quintic Hermite segments: value and slope at each station, curvature zero there
            i = max(k for k, p in enumerate(pts[:-1]) if p[0] <= v)
            (v0, s0), (v1, s1) = pts[i], pts[i + 1]
            w, t = v1 - v0, (v - v0) / (v1 - v0)
            t3, t4, t5 = t ** 3, t ** 4, t ** 5
            return (s0 * (1.0 - 10.0 * t3 + 15.0 * t4 - 6.0 * t5) + s1 * (10.0 * t3 - 15.0 * t4 + 6.0 * t5)
                    + w * (slopes[i] * (t - 6.0 * t3 + 8.0 * t4 - 3.0 * t5) + slopes[i + 1] * (-4.0 * t3 + 7.0 * t4 - 3.0 * t5)))
        for (v0, s0), (v1, s1) in zip(pts, pts[1:]):
            if v0 <= v <= v1:
                t = (v - v0) / (v1 - v0)
                # cosine: no step, no kink. quintic: its second derivative is zero at both ends too, so the curvature does not jump
                if spec.blend == "quintic":
                    return s0 + (s1 - s0) * (t * t * t * (t * (6.0 * t - 15.0) + 10.0))
                # the issued expression, kept to the last bit: the solids of the issued joints depend on it (a reordered product
                # moved the skin by one rounding and a boolean of two nearly coincident skins then failed)
                return s0 + (s1 - s0) * 0.5 * (1.0 - math.cos(math.pi * (v - v0) / (v1 - v0)))
        return 1.0
    return scale, pts


def scaled_profile(d: PrototypeDesign, chord_mm: float, scale: float = 1.0, radius_mm: float | None = None) -> np.ndarray:
    """``cad.printable_profile`` (x/c, z/c) with the thickness about the camber line multiplied by ``scale``. The
    scale fades to 1 over the last quarter of the chord, so the trailing edge keeps its printable thickness."""
    prof = cad.printable_profile(d, chord_mm, radius_mm=radius_mm)
    n = (len(prof) + 1) // 2                                 # Selig order: upper TE→LE, lower LE→TE, same stations
    if not np.allclose(prof[:n, 0], prof[::-1][:n, 0], atol=1e-9):
        raise RuntimeError("The section's two sides do not share their chord stations.")
    half = 0.5 * (prof[:n, 1] + prof[::-1][:n, 1])
    camber = np.concatenate([half, half[::-1][1:]])
    f = np.clip((1.0 - prof[:, 0]) / 0.25, 0.0, 1.0)
    k = 1.0 + (scale - 1.0) * f * f * (3.0 - 2.0 * f)
    return np.column_stack([prof[:, 0], camber + k * (prof[:, 1] - camber)])


def scaled_section(d: PrototypeDesign, radius_mm: float, chord_mm=None, scale: float = 1.0) -> np.ndarray:
    """``cad.section_points`` through ``scaled_profile``."""
    chord, twist = d.section(radius_mm)
    chord = chord if chord_mm is None else chord_mm
    prof = scaled_profile(d, chord, scale, radius_mm)
    pivot, x0, z0 = cad.stacking(d, radius_mm)
    X, Z = (prof[:, 0] - pivot) * chord, prof[:, 1] * chord
    b = math.radians(twist)
    c, s = math.cos(b), math.sin(b)
    return np.column_stack([x0 + X * c + Z * s, np.full(len(prof), radius_mm), z0 - X * s + Z * c])


def _zone_loft(d: PrototypeDesign, radii, chord_of, scale_of):
    """``cad._loft`` through the scaled sections (the same shared spline parameters)."""
    b3d = cad._b3d()
    secs = [scaled_section(d, r, None if chord_of is None else chord_of(r), scale_of(r)) for r in radii]
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(secs[0], axis=0), axis=1))])
    params = [float(x) for x in s / s[-1]]
    return b3d.Solid.make_loft([cad._wire(sec, params) for sec in secs], ruled=False)


def fold_outline(d: PrototypeDesign, spec: ClevisSpec, v0: float, v1: float, fr: dict | None = None, step: float = 0.5) -> np.ndarray:
    """The blade's fold-side outline in plan, in the hinge frame (u, v): for sections ``step`` apart between two span
    positions from the pin, the point of the section that lies furthest toward the fold side. The joint's thickened skin is
    used (``zone_scale``); the thickening does not move a section's nose, so inner and outer blade share this one curve."""
    fr = frame(d, spec) if fr is None else fr
    P, e1, e2 = (np.array(fr[k], dtype=float) for k in ("P", "e1", "e2"))
    scale_of = zone_scale(d, spec, fr)[0] if spec.skin == "blended" else (lambda r: 1.0)
    out = []
    for v in np.arange(v0, v1 + 1e-9, step):
        r = spec.hinge_radius_mm + float(v)
        pts = scaled_section(d, r, None, scale_of(r)) - P
        uv = np.column_stack([pts @ e1, pts @ e2])
        out.append(uv[int(np.argmin(spec.fold * uv[:, 0]))])
    return np.array(out)


def _polar_on(outline: np.ndarray, radius: float) -> float:
    """Polar angle [deg, from +u toward +v] at which an outline crosses a circle about the pin."""
    r = np.hypot(outline[:, 0], outline[:, 1])
    if not r.min() <= radius <= r.max():                              # np.interp would hold the end value without a word
        raise ValueError(f"The outline does not reach the radius {radius:.2f} mm (it runs from {r.min():.2f} to {r.max():.2f}).")
    a = np.degrees(np.arctan2(outline[:, 1], outline[:, 0])) % 360.0
    order = np.argsort(r)
    return float(np.interp(radius, r[order], a[order]))


def fold_plan(d: PrototypeDesign, spec: ClevisSpec, fr: dict | None = None) -> dict:
    """Where the fold closes in plan, from the two outlines alone: at every radius outside the wall circle the fold is free
    until the outer blade's fold-side outline, turned about the pin, reaches the inner blade's. The smallest of these is at the
    wall circle (``first_contact_deg``); further out there is more (the table). Plan only: bodies that pass over one another
    at different heights touch later than this, never earlier. Forward fold only (the polar angles of a rearward fold's
    outlines cross 0/360 and are not unwrapped here)."""
    if spec.fold < 0:
        raise ValueError("fold_plan: forward fold only.")
    fr = frame(d, spec) if fr is None else fr
    Rw = spec.wall_radius_mm
    reach = Rw + 22.0
    inner, outer = fold_outline(d, spec, -reach, -6.0, fr), fold_outline(d, spec, 6.0, reach, fr)
    gap = lambda r: spec.fold * (_polar_on(inner, r) - _polar_on(outer, r))        # noqa: E731
    return {"first_contact_deg": gap(Rw), "inner_on_wall_deg": _polar_on(inner, Rw), "outer_on_wall_deg": _polar_on(outer, Rw),
            "free_fold_by_radius_deg": [(float(x), gap(Rw + x)) for x in (0.0, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0)],
            "what": "plan outlines of the sections in the hinge frame; radius is given as the distance outside the wall radius"}


def _fold_stop_tools(b3d, d: PrototypeDesign, s: ClevisSpec, fr: dict):
    """The stop's cutting bodies in the hinge frame and its numbers: (bite for the outer blade, facet for the inner blade
    in the outer blade's frame at the stop pose or None, meta)."""
    disc, _, sector = _local(b3d)
    Rw, f = s.wall_radius_mm, s.fold
    plan = fold_plan(d, s, fr)
    if s.fold_stop_deg < plan["first_contact_deg"] + 0.5:
        raise ValueError(f"fold_stop_deg {s.fold_stop_deg:g}: the joint's own fold ends at {plan['first_contact_deg']:.2f} deg in plan; a stop "
                         "inside that travel has nothing to cut and would need material added.")
    arc = s.fold_stop_deg - plan["first_contact_deg"]
    if arc > FOLD_STOP_MAX_ARC_DEG:
        raise ValueError(f"fold_stop_deg {s.fold_stop_deg:g}: the bite would take {arc:.1f} deg of the shoulder's arc (at most {FOLD_STOP_MAX_ARC_DEG:g}).")
    reach = Rw + 22.0
    inner = fold_outline(d, s, -reach, -6.0, fr, step=0.1)
    a = math.radians(-f * s.fold_stop_deg)                              # the inner outline as the outer blade sees it at the stop
    q = inner @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    rq = np.hypot(q[:, 0], q[:, 1])
    pad = max(s.fold_stop_pad_mm, 1.0)                                  # without a pad the line is still taken over a short stretch
    zone = (rq >= Rw + FOLD_STOP_PAD_FROM_MM) & (rq <= Rw + FOLD_STOP_PAD_FROM_MM + pad)
    if zone.sum() < 3:
        raise ValueError("fold_stop_deg: the inner blade's outline has no points over the pad's stretch.")
    t = q[zone][-1] - q[zone][0]
    t = t / np.linalg.norm(t)
    nrm = np.array([-t[1], t[0]])
    if (np.array([0.0, Rw + 15.0]) - q[zone][0]) @ nrm < 0:             # a point of the outer blade on its span line: the normal points to it
        nrm = -nrm
    off = float((q[zone] @ nrm).max())                                  # the line the outline's nose touches over the pad
    span = (rq >= Rw - 0.5) & (rq <= Rw + 16.0)
    proud = float((q[span] @ nrm).max() - off)                          # how far the outline stands beyond that line elsewhere in the bite
    if proud > 0.5 * FOLD_STOP_CLEAR_MM:
        raise ValueError(f"fold_stop_deg: the inner blade's outline is not straight enough over the bite ({proud:.2f} mm proud of the pad's line).")
    s0, s1 = sorted((float(q[zone][0] @ t), float(q[zone][-1] @ t)))

    def half(offset, lo=-BIG, hi=BIG):
        """Through the thickness: everything on the inner blade's side of the line nrm.q = offset, between two positions along it."""
        c = [nrm * offset + t * lo, nrm * offset + t * hi, nrm * (offset - BIG) + t * hi, nrm * (offset - BIG) + t * lo]
        face = b3d.Face(b3d.Wire.make_polygon([b3d.Vector(float(x), float(y), -BIG) for x, y in c], close=True))
        return b3d.Solid.extrude(face, b3d.Vector(0.0, 0.0, 2.0 * BIG))
    psi_a = plan["inner_on_wall_deg"] - f * s.fold_stop_deg            # where the inner outline sits on the wall circle at the stop
    lo, hi = sorted((psi_a - f * (6.0 + math.degrees(FOLD_STOP_CLEAR_MM / Rw)), plan["outer_on_wall_deg"] + f * 8.0))
    # the corner only: never the tail, the tab or the far edge. From the tongue's own rim (the lap radius), not from the wall radius:
    # what would stay of the shoulder between the two lies within the pin's in-plane float of the inner blade's nose on the way
    annulus = sector(s.lap_radius_mm - 0.01, Rw + 18.0, lo, hi, -BIG, BIG)
    bite = _bool("&", half(off + FOLD_STOP_CLEAR_MM), annulus)
    root = None
    if s.fold_stop_root_mm > 0.0:
        # the corner's line: where the bite's plane meets the cylinder the annulus begins on, inside the bite's own sector
        c, rl = off + FOLD_STOP_CLEAR_MM, s.lap_radius_mm - 0.01
        if not abs(c) < rl:
            raise ValueError("fold_stop_root_mm: the bite's plane does not cross the tongue's rim on this joint.")
        ends = [nrm * c + t * sg * math.sqrt(rl * rl - c * c) for sg in (-1.0, 1.0)]
        ends = [e for e in ends if lo < math.degrees(math.atan2(e[1], e[0])) % 360.0 < hi]
        if len(ends) != 1:
            raise ValueError(f"fold_stop_root_mm: the bite's plane meets the tongue's rim {len(ends)} times inside its sector (one corner expected).")
        apex = ends[0]
        if s.fold_stop_pad_mm > 0.0 and min(abs(float(apex @ t) - x) for x in (s0, s1)) < s.fold_stop_root_mm + 0.2:
            raise ValueError("fold_stop_root_mm: the root's cylinder would reach the stop's pad on this joint.")
        bite = _bool("+", bite, b3d.Pos(float(apex[0]), float(apex[1]), 0.0) * disc(s.fold_stop_root_mm, -BIG, BIG))
        root = {"radius_mm": s.fold_stop_root_mm, "apex_mm": [float(apex[0]), float(apex[1])],
                "what": "a cylinder along the pin through the line where the bite's plane meets the tongue's rim: the cut's inboard end is "
                        "a round of this radius instead of a sharp inside corner; removal only, outer blade only"}
    facet = None
    if s.fold_stop_pad_mm > 0.0:
        stand = _bool("-", half(off + FOLD_STOP_CLEAR_MM, s0, s1), half(off - FOLD_STOP_FACET_MM))
        bite = _bool("-", bite, _bool("&", stand, annulus))             # the pad stays: its face is FACET inside the nose line
        # the pad comes in obliquely (it slides along the face as it closes) and with the pin's float: the facet is longer than the pad
        facet = _bool("&", _bool("-", half(BIG, s0 - FOLD_STOP_FACET_MARGIN_MM, s1 + FOLD_STOP_FACET_MARGIN_MM), half(off - FOLD_STOP_FACET_MM)),
                      sector(Rw - 0.01, Rw + 18.0, psi_a - 8.0, psi_a + 8.0, -BIG, BIG))
    meta = {"stop_deg": s.fold_stop_deg, "plan_first_contact_deg": plan["first_contact_deg"], "bite_arc_deg": arc,
            "clearance_mm": FOLD_STOP_CLEAR_MM, "clearance_what": "normal distance in plan between the bite's face and the inner blade's "
            "fold-side outline at the stop pose; the bodies' own surfaces are at least this far apart there",
            "outline_proud_of_the_pad_line_mm": proud, "pad_mm": s.fold_stop_pad_mm, "pad_from_wall_mm": FOLD_STOP_PAD_FROM_MM,
            "sector_deg": [lo, hi], "max_reach_mm": FOLD_STOP_MAX_REACH_MM,
            "pad_along_the_face_mm": (s1 - s0) if s.fold_stop_pad_mm > 0.0 else 0.0,     # pad_mm is a span of radius; the face is oblique to it
            "pad_proud_of_the_bite_face_mm": (FOLD_STOP_CLEAR_MM + FOLD_STOP_FACET_MM) if s.fold_stop_pad_mm > 0.0 else 0.0,
            "facet_mm": FOLD_STOP_FACET_MM if s.fold_stop_pad_mm > 0.0 else 0.0, "root": root,
            "what": "the outer blade's fold-side shoulder corner cut by a plane parallel to the pin axis (the inner blade's outline at "
                    "the stop pose, set off by the clearance); a pad left on that plane meets a facet on the inner blade's nose at the stop "
                    "angle. The cut's outboard end is an outside corner of the body; its inboard end, where the plane leaves the tongue's rim, is "
                    "an inside corner through the tongue's layer (sharp unless ``root`` is given); the pad has its own two"}
    return bite, facet, meta


def span_radii(d: PrototypeDesign, r0: float, r1: float, step: float = 3.0, tip_loft: str = "grid") -> list:
    """Section radii of a blade loft from ``r0`` to ``r1``. "grid": ``cad._radii``. "stations": the same grid up to TIP_ZONE of
    the tip radius, then the planform's own stations up to the last one (never beyond it: there the section is held)."""
    if tip_loft not in TIP_LOFTS:
        raise ValueError("tip_loft: 'grid' or 'stations'.")
    zone = TIP_ZONE * d.planform.tip_radius_mm
    if tip_loft == "grid" or r1 <= zone:
        return cad._radii(d, r0, r1, step)
    last = d.planform.stations[-1][0]
    if r0 >= last - 0.25 * step:
        raise ValueError("tip_loft='stations': the loft has to start inboard of the planform's last station.")
    end = min(r1, last)
    grid = cad._radii(d, r0, zone, step) if r0 < zone - 1e-9 else [float(r0)]
    own = [float(s[0]) for s in d.planform.stations if grid[-1] + 0.25 * step < s[0] < end - 1e-9]
    return grid + own + [float(end)]


def span_loft(d: PrototypeDesign, r0: float, r1: float, step: float = 3.0, tip_loft: str = "grid", scale_of=None):
    """One blade loft from ``r0`` to ``r1`` (blade frame), plain or through the joint's scaled sections (``scale_of``). With
    "stations" a length beyond the planform's last station is a prism of that station's section, joined to the loft: the
    section the planform holds there, exactly, instead of a spline through repeated sections."""
    b3d = cad._b3d()
    radii = span_radii(d, r0, r1, step, tip_loft)
    sec_of = (lambda r: cad.section_points(d, r)) if scale_of is None else (lambda r: scaled_section(d, r, None, scale_of(r)))
    body = cad._loft(d, radii, 0.0) if scale_of is None else _zone_loft(d, radii, None, scale_of)
    last = d.planform.stations[-1][0]
    if tip_loft == "stations" and r1 > last + 1e-6 and radii[-1] >= last - 1e-9:
        a = sec_of(last)
        b = a.copy()
        b[:, 1] = r1
        t = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
        params = [float(x) for x in t / t[-1]]
        prism = b3d.Solid.make_loft([cad._wire(a, params), cad._wire(b, params)], ruled=True)
        body = _solid(_bool("+", body, prism), "blade loft with its held end")
    return body


def _cheek_span(d, spec, fr, scale_of, v: float):
    """Chord-wise extent (u0, u1) in the hinge frame over which a cheek cut from the thickened section at span
    position v is at least ``cheek_min`` thick, and the mean thickness of the thinner cheek over it; or None."""
    sec = scaled_section(d, spec.hinge_radius_mm + v, None, scale_of(spec.hinge_radius_mm + v)) - fr["P"]
    u, w = sec @ fr["e1"], sec @ fr["n"]
    m = len(sec) // 2
    grid = np.linspace(u.min() + 1e-6, u.max() - 1e-6, 400)
    up = np.interp(grid, u[:m + 1][::-1], w[:m + 1][::-1])
    lo = np.interp(grid, u[m:], w[m:])
    need = 0.5 * spec.tongue_mm + spec.axial_gap_mm + spec.cheek_min_mm
    ok = (up >= need) & (lo <= -need)
    if not ok.any():
        return None
    i = np.flatnonzero(ok)
    slot = need - spec.cheek_min_mm
    return float(grid[i[0]]), float(grid[i[-1]]), float(np.minimum(up - slot, -lo - slot)[ok].mean())


FILL_STATION_MM = 2.0                      # span between the sections a fill's outline is read on
FILL_EDGE_MM = 1.0                         # a fill that holds to within this of a blade edge is kept to that edge


def fill_regions(d: PrototypeDesign, spec: ClevisSpec, fr: dict, scale_of, below_mm: float, above_mm: float, v0: float, v1: float) -> list:
    """Polygons (u, v) of the hinge frame over which the thickened section has its lower skin at or below the height
    ``below_mm`` and its upper skin at or above ``above_mm`` (w of the hinge frame): where a layer between those two
    heights is the blade's own material. Read like the cheek band, on the section itself: every ``FILL_STATION_MM`` of
    span from ``v0`` to ``v1`` the longest stretch of the chord that holds both, joined by straight lines. An end that
    comes within ``FILL_EDGE_MM`` of the section's own edge is carried past that edge: what is left there is the
    section's own corner, and a wall that close to the nose would follow its skin (the kernel then returns an invalid
    solid). Inside that last millimetre the layer runs out to nothing with the section: the rim kept there is thinner
    than the fill value, as the nose itself is. Stations that hold nowhere end a polygon, and so does a station whose
    longest stretch does not overlap the one before it (two separate stretches are never bridged); a single station
    makes none."""
    runs, run = [], []
    for v in np.linspace(v0, v1, int(math.ceil((v1 - v0) / FILL_STATION_MM)) + 1):
        sec = scaled_section(d, spec.hinge_radius_mm + v, None, scale_of(spec.hinge_radius_mm + v)) - fr["P"]
        u, w = sec @ fr["e1"], sec @ fr["n"]
        m = len(sec) // 2
        grid = np.linspace(u.min() + 1e-6, u.max() - 1e-6, 400)
        ok = (np.interp(grid, u[:m + 1][::-1], w[:m + 1][::-1]) >= above_mm) & (np.interp(grid, u[m:], w[m:]) <= below_mm)
        edges = np.flatnonzero(np.diff(np.concatenate(([0], ok.astype(int), [0]))))          # starts and ends of the stretches
        i0, i1 = max(zip(edges[::2], edges[1::2] - 1), key=lambda ab: ab[1] - ab[0], default=(0, 0))
        if not i1 > i0:                                                                      # nowhere, or at one sample only
            runs, run = runs + [run], []
            continue
        if run and (grid[i0] > run[-1][4] or grid[i1] < run[-1][3]):                         # the stretch jumped: not the same region
            runs, run = runs + [run], []
        u0 = float(grid[i0]) if grid[i0] - grid[0] >= FILL_EDGE_MM else float(grid[0]) - 5.0
        u1 = float(grid[i1]) if grid[-1] - grid[i1] >= FILL_EDGE_MM else float(grid[-1]) + 5.0
        run.append((u0, u1, float(v), float(grid[i0]), float(grid[i1])))
    # counter-clockwise, as the band is given: up the far chain, back down the near one (a prism is extruded along the face's normal)
    return [[(b, v) for _, b, v, *_ in r] + [(a, v) for a, _, v, *_ in reversed(r)] for r in runs + [run] if len(r) > 1]


FILL_SWEEP_GAP_MM = 0.4                    # a raised fill stays this far, in plan, from every cheek it passes on its way


def _in_polygons(x, y, polys) -> np.ndarray:
    """Which points (arrays x, y) lie inside any of the polygons (even-odd rule)."""
    inside = np.zeros(np.shape(x), dtype=bool)
    for poly in polys:
        hit = np.zeros(np.shape(x), dtype=bool)
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if y0 == y1:
                continue
            cross = ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            hit ^= cross
        inside |= hit
    return inside


def sweep_free_regions(polys: list, fold: int, travel_deg: float, r_out: float, gap_mm: float = FILL_SWEEP_GAP_MM) -> list:
    """Polygons (u, v) about the pin, out to ``r_out``, of the points that stay at least ``gap_mm`` (in plan) away from every
    polygon of ``polys`` while they turn about the pin through the fold (``fold`` x 0 to ``travel_deg``): where a body that
    turns with the outer blade never passes over or under a cheek whose outline is ``polys``.

    Read on a polar grid (0.2 mm, 0.5 deg): at each angle the largest radius that lies in a polygon or within the gap of
    one; a point is free when its radius is beyond that, by one grid step, at every angle of its arc. Counter-clockwise
    polygons with 1 deg vertices; an empty list when no point is free."""
    step_r, step_a = 0.2, 0.5
    rs = np.arange(step_r, r_out + step_r, step_r)
    al = np.radians(np.arange(0.0, 360.0, step_a))
    R, A = np.meshgrid(rs, al, indexing="ij")
    X, Y = R * np.cos(A), R * np.sin(A)
    near = _in_polygons(X, Y, polys)
    for k in range(8):                                                    # the gap, as eight offsets of the point
        near |= _in_polygons(X + gap_mm * math.cos(0.25 * math.pi * k), Y + gap_mm * math.sin(0.25 * math.pi * k), polys)
    rho = np.where(near, R, 0.0).max(axis=0)                              # per angle: how far out a cheek (with its gap) reaches
    n = int(round(travel_deg / step_a))
    reach = rho.copy()
    for k in range(1, n + 1):                                             # the largest of them over the arc the point turns through
        reach = np.maximum(reach, np.roll(rho, -fold * k))
    r_min = reach + step_r
    free = r_min < r_out - 0.5
    if not free.any():
        return []
    idx = np.arange(len(al))
    if free.all():
        runs = [idx]
    else:
        start = int(np.flatnonzero(~free)[0])                             # begin at a blocked angle, so that no run wraps
        order = np.roll(idx, -start)
        runs, run = [], []
        for i in order:
            if free[i]:
                run.append(i)
            elif run:
                runs, run = runs + [np.array(run)], []
        if run:
            runs.append(np.array(run))
    out = []
    for run in runs:
        pick = run[::2] if len(run) > 2 else run                          # 1 deg vertices
        if len(pick) < 2:
            continue
        ang = np.unwrap(al[pick])
        out.append([((r_out + 1.0) * math.cos(a), (r_out + 1.0) * math.sin(a)) for a in ang] +
                   [(float(r_min[i]) * math.cos(a), float(r_min[i]) * math.sin(a)) for i, a in zip(pick[::-1], ang[::-1])])
    return out


def cheek_band(d: PrototypeDesign, spec: ClevisSpec, fr: dict, scale_of) -> list:
    """Polygon (u, v) inside which the blended cheeks exist: where the thickened section leaves at least
    ``cheek_min`` of material over the slot. Outside it, inside the wall radius, the inner body is cut away: no
    feather edges."""
    Rt, Rw = spec.lap_radius_mm, spec.wall_radius_mm
    spans = {v: _cheek_span(d, spec, fr, scale_of, v) for v in (-(Rw + 1.0), 0.0, Rt)}
    if any(s is None for s in spans.values()):
        raise ValueError("Kalınlaştırılmış kesit yanaklar için yeterli et bırakmıyor (rim_cheek_mm / cheek_min_mm).")
    (a0, a1, _), (b0, b1, _), (c0, c1, _) = spans[-(Rw + 1.0)], spans[0.0], spans[Rt]
    return [(a0, -(Rw + 1.0)), (a1, -(Rw + 1.0)), (b1, 0.0), (c1, Rt + 1.0), (c0, Rt + 1.0), (b0, 0.0)]


def surface_report(d: PrototypeDesign, spec: ClevisSpec) -> dict:
    """How the deployed surface differs from the reference blade around the joint (geometry only).

    "plates": the flat cheeks and the root block stand proud of the blade by a step. "blended": the surface is the
    thickened section; what is reported is its smooth deviation from the reference section, the span it covers and
    the thickness ratio it reaches. The slot's openings at the leading and trailing edge, the gaps and the recess
    beside the cheeks remain in both and are listed."""
    fr = frame(d, spec)
    t_n = fr["blade_thickness_at_pin_mm"] * math.cos(math.radians(fr["tilt_deg"]))
    gaps = {"axial_gap_mm": spec.axial_gap_mm, "radial_gap_mm": spec.radial_gap_mm, "face_gap_mm": spec.face_gap_mm}
    if spec.skin == "plates":
        step = 0.5 * (spec.thickness_mm - t_n)
        return {"skin": "plates", "abrupt_step_mm": step, "smooth_deviation_mm": 0.0, "max_thickness_ratio": t_n / fr["chord_mm"],
                "affected_span_mm": spec.lap_radius_mm + spec.wall_radius_mm + spec.root_length_mm,
                "affected_chord_mm": min(2.0 * spec.lap_radius_mm, fr["chord_mm"]), "thickness_at_pin_mm": t_n,
                "reference_thickness_at_pin_mm": t_n, "sections": [], **gaps,
                "note": "flat plates and a root block proud of both blade surfaces by the step, with sharp edges"}
    scale_of, pts = zone_scale(d, spec, fr)
    rows, worst, ratio = [], 0.0, 0.0
    for v in np.arange(pts[0][0], pts[-1][0] + 1e-9, 2.0):
        r = spec.hinge_radius_mm + float(v)
        chord, _ = d.section(r)
        ref, new = cad.printable_profile(d, chord, radius_mm=r), None
        k = scale_of(r)
        n = (len(ref) + 1) // 2
        half = 0.5 * (ref[:n, 1] - ref[::-1][:n, 1])           # half thickness of the reference at each station
        f = np.clip((1.0 - ref[:n, 0]) / 0.25, 0.0, 1.0)
        dev = float(((k - 1.0) * f * f * (3.0 - 2.0 * f) * half).max() * chord)
        tc = float((2.0 * (1.0 + (k - 1.0) * f * f * (3.0 - 2.0 * f)) * half).max())
        worst, ratio = max(worst, dev), max(ratio, tc)
        rows.append({"v_mm": float(v), "radius_mm": r, "scale": float(k), "deviation_each_side_mm": dev, "thickness_ratio": tc})
    recess = spec.axial_gap_mm + spec.cheek_min_mm            # beside the cheeks: section surface down to the tongue's face
    return {"skin": "blended", "abrupt_step_mm": 0.0, "smooth_deviation_mm": worst, "max_thickness_ratio": ratio,
            "affected_span_mm": pts[-1][0] - pts[0][0], "affected_chord_mm": 0.75 * fr["chord_mm"],
            "thickness_at_pin_mm": spec.thickness_mm, "reference_thickness_at_pin_mm": t_n, "zone_points": pts,
            "recess_beside_cheeks_mm": recess, "sections": rows, **gaps,
            "note": "smooth thickening of the section about its camber line; not an unchanged airfoil. The slot stays "
                    "open at both edges, and beside the cheeks the surface drops to the tongue's face by the recess"}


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


def _inside(a, b, what: str, at_least: float = 0.5):
    """``a`` cut to what lies inside ``b`` (a thin joint feature inside the lofted blade section).

    The kernel has returned an empty intersection of a tongue tab with the spline loft it lies in, with no error; the
    outer body then came out without its tab and stop tail (no stop, no material around the pin) and still passed as
    a valid solid. So the intersection is taken in both operand orders and as a double cut, the largest result is
    kept, and a result holding less than ``at_least`` of ``a``'s volume is a failure, never a part."""
    full, best, size = volume(a), None, -1.0
    for make in (lambda: _bool("&", a, b), lambda: _bool("&", b, a), lambda: _bool("-", a, _bool("-", a, b))):
        try:
            piece = make()
        except KernelFailure:
            continue
        v = volume(piece)
        if v > full * (1.0 + 1e-6) + OVERLAP_MM3:              # more than the feature itself: not an intersection
            continue
        if v > size:
            best, size = piece, v
        if size >= at_least * full:
            break
    if best is None or size < at_least * full:
        raise RuntimeError(f"{what}: the kernel returned {max(size, 0.0):.1f} of {full:.1f} mm³ inside the blade section")
    return best


UNION_TOL_MM3 = 0.5                        # two lofts through the same sections differ by a few 0.01 mm³ over a tab


def _fused(a, b, what: str, low_mm3: float, high_mm3: float):
    """``a`` and ``b`` as one body, whose volume the caller knows to lie between ``low`` and ``high``.

    For the union of a tongue tab with the blade body it joins the kernel has returned an empty shape, one of the
    two parts alone and a body some mm³ short, each time with no error. A union outside its bounds is a failure,
    never a part."""
    out = _bool("+", a, b)
    v = volume(out)
    if not low_mm3 - UNION_TOL_MM3 <= v <= high_mm3 + UNION_TOL_MM3:
        raise KernelFailure(f"{what}: the union came back as {v:.2f} mm³, outside {low_mm3:.2f} to {high_mm3:.2f} mm³")
    return out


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


def tail_root_fillet(tab_radius_mm: float, flank_deg: float, side: int, radius_mm: float) -> dict:
    """The circle that rounds the corner between the tab circle (about the pin) and a flank of the stop tail (a ray from
    the pin at ``flank_deg``), on the side away from the tail (``side`` = +1 toward larger angles): its centre, and the
    points where it meets the flank and the tab circle. Hinge plane, mm."""
    a = math.radians(flank_deg)
    e_r, e_o = np.array([math.cos(a), math.sin(a)]), side * np.array([-math.sin(a), math.cos(a)])
    along = math.sqrt((tab_radius_mm + radius_mm) ** 2 - radius_mm ** 2)
    centre = along * e_r + radius_mm * e_o
    return {"centre": centre, "on_flank": along * e_r, "on_tab": tab_radius_mm * centre / np.linalg.norm(centre), "flank_dir": e_r}


def _tail_root_fill(b3d, tab_radius_mm, flank_deg, side, radius_mm, w0, w1):
    """Material between a tail flank, the tab circle and their fillet circle (overlapping the tab and the tail)."""
    f = tail_root_fillet(tab_radius_mm, flank_deg, side, radius_mm)
    c = f["centre"]
    p1, p2 = math.atan2(*(f["on_flank"] - c)[::-1]), math.atan2(*(f["on_tab"] - c)[::-1])
    sweep = (p2 - p1 + math.pi) % (2.0 * math.pi) - math.pi          # the short way round: the concave arc that faces the corner
    arc = [c + radius_mm * np.array([math.cos(p1 + sweep * k / 16.0), math.sin(p1 + sweep * k / 16.0)]) for k in range(17)]
    pts = [0.6 * tab_radius_mm * f["flank_dir"]] + arc + [0.6 * f["on_tab"]]
    area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    return b3d.Pos(0.0, 0.0, w0) * b3d.extrude(b3d.Polygon(*[tuple(float(v) for v in q) for q in pts], align=None), w1 - w0)


def _seat_cut(b3d, seat_radius_mm: float, plane_mm: float, sign: float, cove_mm: float = SEAT_COVE_MM, reach_mm: float = 30.0):
    """What is removed above a knuckle plane (w = sign x plane) for a seat with a land: everything over the flat ring,
    and beyond it everything over a quarter-circle cove of ``SEAT_COVE_MM`` that leaves the seat plane tangentially.
    A solid of revolution about the pin axis (the cove as 16 straight segments)."""
    rho = cove_mm
    arc = [(seat_radius_mm + rho * math.sin(a), plane_mm + rho * (1.0 - math.cos(a))) for a in np.linspace(0.0, 0.5 * math.pi, 17)]
    profile = [(0.0, plane_mm)] + arc + [(seat_radius_mm + rho, plane_mm + reach_mm), (0.0, plane_mm + reach_mm)]
    face = b3d.Plane.XZ * b3d.Polygon(*[(r, sign * z) for r, z in profile], align=None)
    return b3d.revolve(face, b3d.Axis.Z, 360.0)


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
    blended = s.skin == "blended"
    if blended:
        scale_of, zone = zone_scale(d, s, fr)
        loft = lambda radii, chord_of=None: _zone_loft(d, radii, chord_of, scale_of)        # noqa: E731
    else:
        zone = None
        loft = lambda radii, chord_of=None: cad._loft(d, radii, 0.0, chord_of=chord_of)     # noqa: E731
    # the blends are 10-16 mm long; at 2 mm spacing the kernel returned empty intersections with this loft
    step = 3.0 if blended else 4.0
    blade_in = loft(cad._radii(d, max(r_in - 2.0, hub_r - 1.5), rj + Rw + 6.0, step), _root_chord(d))
    out_from = rj - Rw - 6.0                                 # where the outer loft begins, inboard of the pin
    blade_out = span_loft(d, out_from, min(r_out + 2.0, tip), step, s.tip_loft, scale_of if blended else None)
    f = s.fold
    # the fold-side edge line: cheeks, tongue and root block stop just inside it (a flat for printing, and no
    # paddle beyond the blade edge)
    clip = box(-(a - s.edge_clip_mm), BIG, -BIG, BIG, -BIG, BIG) if f > 0 else box(-BIG, b - s.edge_clip_mm, -BIG, BIG, -BIG, BIG)
    far = (b - 1.0) if f > 0 else -(a - 1.0)                 # the root block's other chordwise end
    u0, u1 = (-(a - s.edge_clip_mm), far) if f > 0 else (far, b - s.edge_clip_mm)
    lap_all, tongue_layer = disc(Rw, -BIG, BIG), box(-BIG, BIG, -BIG, BIG, -0.5 * tt, 0.5 * tt)
    hole = disc(0.5 * s.hole_diameter_mm, -BIG, BIG)
    psi_t, dl = 270.0, s.tail_half_angle_deg                 # the stop tail points inboard in the open pose
    band = cheek_band(d, s, fr, scale_of) if blended else None
    prism = (b3d.Pos(0.0, 0.0, -BIG) * b3d.extrude(b3d.Polygon(*band, align=None), 2 * BIG)) if blended else None

    def kept(below_mm, above_mm, v_to):
        """The prisms (hinge frame) over ``fill_regions``: planar walls, like the band's."""
        return [b3d.Pos(0.0, 0.0, -BIG) * b3d.extrude(b3d.Polygon(*poly, align=None), 2 * BIG)
                for poly in fill_regions(d, s, fr, scale_of, below_mm, above_mm, -(Rw + 1.0), v_to)]
    design_travel = travel_law(fold_edge_distance(fr, s), Rw) + s.fold_relief_deg     # the pocket and the sweeps follow it
    if s.fold_stop_deg > 0.0:
        design_travel = s.fold_stop_deg                          # with a stop the travel is designed, not left to the edges

    # outer: blade outboard of the split; inside the lap radius only its tongue layer. Inboard of the split the
    # tongue is a tab around the pin and the stop tail on a radial arm (a full disc would add mass on one side of
    # the pin and turn the centrifugal moment forward)
    tail = sector(0.5 * s.tab_radius_mm, Rt + s.tail_reach_mm, psi_t - dl, psi_t + dl, -0.5 * tt, 0.5 * tt)
    tongue = _bool("+", disc(s.tab_radius_mm, -0.5 * tt, 0.5 * tt), tail)
    if s.tail_root_fillet_mm > 0.0:                          # the two corners where the tail leaves the tab, rounded
        tongue = _bool("+", tongue, *[_tail_root_fill(b3d, s.tab_radius_mm, psi_t + sg * dl, sg, s.tail_root_fillet_mm, -0.5 * tt, 0.5 * tt)
                                      for sg in (-1, 1)])
    lobes, n_arms = None, 0
    if s.tongue_fill_mm > 0.0:
        # the tongue's layer inboard of the split, inside the lap radius, beside the band of the two cheeks: where a cheek is missing
        # the layer is the blade's own surface or lies open. Kept where the layer's lower face is inside the section and its
        # thickness there is at least the fill value (the section's upper skin may cut it thinner toward an edge)
        inb = box(-BIG, BIG, -BIG, -0.5 * s.face_gap_mm, -BIG, BIG)
        beside = _bool("-", _bool("&", disc(Rt, -0.5 * tt, 0.5 * tt), inb), prism)
        raised = []
        if s.tongue_fill_flush:
            # the pocket's ring beside the tail's free flank, out to the tail's own radius: the tail's path, empty when deployed
            beside = _bool("+", beside, _bool("&", sector(Rt - 0.01, Rt + s.tail_reach_mm, *sorted((psi_t + f * dl, psi_t + f * 90.0)), -0.5 * tt, 0.5 * tt), inb))
            # and on each side of the slot, inside the lap radius: where no cheek of that side lies over the fill's whole way through the
            # fold (the pocket's margin of 8 deg included), the fill reaches from the tongue's far face to the skin of that side
            for sg in (1.0, -1.0):
                h = sg * (slot + s.cheek_fill_mm)
                cheek = [band] + (fill_regions(d, s, fr, scale_of, h, h, -(Rw + 1.0), Rt + 1.0) if s.cheek_fill_mm > 0.0 else [])
                free = sweep_free_regions(cheek, f, design_travel + 8.0, Rt)
                if free:
                    top = 0.5 * T + 0.5                                  # just past the knuckle's skin: the section cuts it to the skin
                    tall = _bool("-", _bool("&", disc(Rt, -0.5 * tt, top) if sg > 0 else disc(Rt, -top, 0.5 * tt), inb), prism)
                    raised.append(_bool("&", tall, _bool("+", *[b3d.Pos(0.0, 0.0, -BIG) * b3d.extrude(b3d.Polygon(*poly, align=None), 2 * BIG) for poly in free])
                                        if len(free) > 1 else b3d.Pos(0.0, 0.0, -BIG) * b3d.extrude(b3d.Polygon(*free[0], align=None), 2 * BIG)))
        thick = kept(-0.5 * tt, -0.5 * tt + s.tongue_fill_mm, 0.0)
        if thick:
            cover = thick[0] if len(thick) == 1 else _bool("+", *thick)
            lobes = g(_bool("&", beside if not raised else _bool("+", beside, *raised), cover))
            if not volume(lobes) > 0.0:
                lobes = None
        if lobes is not None:
            # a piece that does not reach the tab or the tail hangs on a radial arm in the tongue's layer, as the tail does
            arms, loose = [], []
            for piece in b3d.Compound(_w(lobes)).solids():
                if volume(_bool("&", piece, g(tongue))) > TONGUE_FILL_JOIN_MM3:
                    continue
                c = (loc.inverse() * piece).center()                     # the arm runs to the piece's own centre of mass
                arms.append(b3d.Rot(0.0, 0.0, math.degrees(math.atan2(c.Y, c.X))) * box(0.5 * s.tab_radius_mm, math.hypot(c.X, c.Y), -0.5 * TONGUE_FILL_ARM_MM,
                                                                                         0.5 * TONGUE_FILL_ARM_MM, -0.5 * tt, 0.5 * tt))
                loose.append(piece)
            if arms:
                tongue, n_arms = _bool("+", tongue, *arms), len(arms)
                for piece in loose:                                      # a piece its arm misses (a crescent's centre lies outside it) is refused
                    if not volume(_bool("&", piece, g(tongue))) > TONGUE_FILL_JOIN_MM3:
                        raise ValueError("tongue_fill_mm: a piece of the fill is not joined to the tongue by its arm on this blade.")
    outer = _bool("&", blade_out, g(box(-BIG, BIG, 0.5 * s.face_gap_mm, BIG, -BIG, BIG)))
    outer = _bool("-", outer, g(_bool("-", lap_all, tongue_layer)))
    # blended: the tab and the tail stay inside the section, like the rest of the tongue layer
    tongue_blade = g(tongue) if lobes is None else _bool("+", g(tongue), lobes)
    tab, tab_skin = (_inside(tongue_blade, blade_in, "tongue tab and stop tail"), "inner loft") if blended else (g(tongue), None)
    v_body, inboard = volume(outer), g(box(-BIG, BIG, -BIG, 0.5 * s.face_gap_mm, -BIG, BIG))

    def with_tab(piece):
        # inboard of the split the body has no material, so that part of the tab is all new; outboard of it a blended tab
        # lies in the tongue layer the body already has and adds nothing (a plates tab may stand proud of the blade)
        new = volume(_bool("&", piece, inboard))
        if not new > 0.0:                                        # an empty cut here would make a union without the tab pass
            raise KernelFailure("tongue (outer): the tab's part inboard of the split came back empty")
        return _fused(outer, piece, "tongue (outer)", v_body + new, v_body + (new if blended else volume(piece)))
    try:
        joined = with_tab(tab)
    except KernelFailure:
        # The tab is cut to the inner loft and joined to a body cut from the outer loft. The two lofts pass through
        # the same sections at different stations, so over the knuckle their skins lie a fraction of a micron apart.
        # Where the tab reaches the skin the kernel then has two surfaces that nearly coincide, and for some station
        # sets (the 12/15 mm stub of a forward-fold joint with its pin at 55 % chord) it returns an empty or a short
        # union, with no error. The same tab and tail are then cut to the outer loft, the skin the body already has:
        # one surface instead of two. Only where that loft holds the whole tail.
        if not blended or rj - (Rt + s.tail_reach_mm) < out_from + 0.5:
            raise
        tab, tab_skin = _inside(tongue_blade, blade_out, "tongue tab and stop tail (outer loft)"), "outer loft"
        joined = with_tab(tab)
    outer = _bool("-", joined, g(hole))
    if s.fold_relief_deg > 0.0:
        # The fold closes where the outer blade's shoulder corner on the fold side, turning about the pin at the wall radius,
        # meets the inner blade. That corner is where the fold-side edge line crosses the wall circle; it is cut back by the
        # relief angle along a radial face, through the whole thickness, outside the wall radius only.
        cos_h = fold_edge_distance(fr, s) / Rw
        if not cos_h < 1.0:
            raise ValueError("fold_relief_deg: the fold-side edge does not cross the wall circle on this joint.")
        phi = math.degrees(math.acos(-cos_h if f > 0 else cos_h))          # polar angle of the corner, outboard half
        lo_h, hi_h = (phi - s.fold_relief_deg, phi + 25.0) if f > 0 else (phi - 25.0, phi + s.fold_relief_deg)
        outer = _bool("-", outer, g(sector(Rw - 0.01, BIG, lo_h, hi_h, -BIG, BIG)))

    # inner: blade inboard of the split without the lap disc; thick root block; two cheeks; slot; tail pocket
    root = box(u0, u1, -(Rw + s.root_length_mm), -0.5 * s.face_gap_mm, -0.5 * T, 0.5 * T)
    cheeks = _bool("&", disc(Rt, -0.5 * T, 0.5 * T), clip)
    lo, hi = sorted((psi_t - f * dl, psi_t + f * (dl + design_travel + 8.0)))
    pocket = sector(Rt - 0.6, Rt + s.tail_reach_mm + s.radial_gap_mm, lo - (0.0 if f > 0 else 0.6), hi + (0.6 if f > 0 else 0.0),
                    -slot, slot)
    inboard = _bool("&", blade_in, g(box(-BIG, BIG, -BIG, -0.5 * s.face_gap_mm, -BIG, BIG)))
    if blended:
        # the cheeks are the thickened section itself inside the lap radius; inside the wall radius the body exists
        # only where a cheek is thick enough (the band), so no feather edge is left beside the slot
        inner = _bool("+", inboard, _bool("&", blade_in, g(disc(Rt, -BIG, BIG))))
        if s.cheek_fill_mm > 0.0:
            # each side of the slot on its own: outside the band a cheek stays where the section still holds the height that lies
            # the fill value beyond the slot's face on that side, i.e. where that cheek alone is at least that thick
            for sg in (1.0, -1.0):
                h = sg * (slot + s.cheek_fill_mm)
                inner = _bool("-", inner, g(_bool("-", disc(Rw, 0.0, BIG) if sg > 0 else disc(Rw, -BIG, 0.0), prism, *kept(h, h, Rt + 1.0))))
        else:
            inner = _bool("-", inner, g(_bool("-", lap_all, prism)))
        # flat seats for the pin head and the clip at the knuckle faces: the section is curved there, and it is at
        # least as thick as the knuckle on the pin's chord line, so these cuts take a few tenths at most
        sr, ch = s.seat_radius_mm, s.cheek_mm
        if s.seat_land:
            # Where the skin lies below a knuckle plane the cheek is filled up to it inside the seat radius, with a 45 degree
            # skirt down to the skin, and only inside the cheek's own outline. Nothing is cut below the knuckle planes, so
            # no cheek gets thinner than its section.
            cone = b3d.Solid.make_cone
            land = _bool("+", b3d.Pos(0.0, 0.0, 0.5 * T - ch) * cone(sr + ch, sr, ch), b3d.Pos(0.0, 0.0, -0.5 * T) * cone(sr, sr + ch, ch))
            inner = _bool("+", inner, g(_bool("&", land, prism)))
            # and where the skin stands above a plane it is cut away flat inside the seat radius and then along a cove of
            # SEAT_COVE_MM radius, tangent to the seat: the pocket has no wall and no sharp inside corner at its foot
            inner = _bool("-", inner, g(_seat_cut(b3d, sr, 0.5 * T, 1.0, s.seat_cove_mm)), g(_seat_cut(b3d, sr, 0.5 * T, -1.0, s.seat_cove_mm)))
        else:                                               # as issued: plain spot faces
            inner = _bool("-", inner, g(disc(sr, 0.5 * T, BIG)), g(disc(sr, -BIG, -0.5 * T)))
    else:
        band = None
        inner = _bool("+", _bool("-", inboard, g(lap_all)), g(_bool("+", root, cheeks)))
    # the slot and the tail's pocket are cut from everything, the blade's own material included
    inner = _bool("-", inner, g(disc(Rw, -slot, slot)), g(pocket), g(hole))
    if s.face_land_mm > 0.0:
        # the cheeks' slot faces set back outside an annular land around the hole: the tongue is guided by the lands
        ring = lambda w0, w1: _bool("-", disc(Rw, w0, w1), disc(s.face_land_mm, -BIG, BIG))       # noqa: E731
        inner = _bool("-", inner, g(ring(slot, slot + FACE_LAND_RELIEF_MM)), g(ring(-slot - FACE_LAND_RELIEF_MM, -slot)))
    if s.hole_relief_mm > 0.0:
        # the hole's entries eased by a chamfer: both tongue faces, and the slot side of both cheeks (where a tilted pin met a rim)
        c, rh, cone = s.hole_relief_mm, 0.5 * s.hole_diameter_mm, b3d.Solid.make_cone
        outer = _bool("-", outer, g(b3d.Pos(0.0, 0.0, 0.5 * tt - c) * cone(rh, rh + c, c)), g(b3d.Pos(0.0, 0.0, -0.5 * tt) * cone(rh + c, rh, c)))
        inner = _bool("-", inner, g(b3d.Pos(0.0, 0.0, slot) * cone(rh + c, rh, c)), g(b3d.Pos(0.0, 0.0, -slot - c) * cone(rh, rh + c, c)))
    if stub_mm is not None:                                  # flat cut ends of the specimen
        keep = cad._box(b3d, -BIG, BIG, r_in, r_out, -BIG, BIG)
        inner, outer = _bool("&", inner, keep), _bool("&", outer, keep)
    fold_stop = None
    if s.fold_stop_deg > 0.0:
        bite, facet, fold_stop = _fold_stop_tools(b3d, d, s, fr)
        before, uncut = (volume(outer), volume(inner)), outer
        outer = _bool("-", outer, g(bite))
        if facet is not None:                                    # turned from the outer blade's frame at the stop into the inner blade's
            inner = _bool("-", inner, b3d.Compound(g(facet)).rotate(b3d.Axis(tuple(P), tuple(n)), f * s.fold_stop_deg))
    inner, outer = _solid(inner, "clevis (inner)"), _solid(outer, "tongue (outer)")
    if fold_stop is not None:
        fold_stop["removed_outer_mm3"], fold_stop["removed_inner_mm3"] = before[0] - volume(outer), before[1] - volume(inner)
        piece = loc.inverse() * b3d.Compound(_bool("-", uncut, outer))  # what the bite took, sampled on its edges (slivers may not tessellate)
        gone = np.array([[q.X, q.Y] for e in piece.edges() for q in (e.position_at(t) for t in np.linspace(0.0, 1.0, 40))])
        if fold_stop["removed_outer_mm3"] <= 0.0 or not len(gone):
            raise ValueError(f"fold_stop_deg {s.fold_stop_deg:g}: the bite removes nothing from the outer blade.")
        fold_stop["reach_mm"] = float(np.hypot(gone[:, 0], gone[:, 1]).max() - Rw)       # how far outside the wall radius the cut goes
        polar = np.degrees(np.arctan2(gone[:, 1], gone[:, 0])) % 360.0
        lo, hi = fold_stop["sector_deg"]
        # bounded, or refused: a cut that runs to the limits of its sector or far up the blade is not a corner relief any more
        if fold_stop["reach_mm"] > FOLD_STOP_MAX_REACH_MM:
            raise ValueError(f"fold_stop_deg {s.fold_stop_deg:g}: the bite would reach {fold_stop['reach_mm']:.1f} mm outside the wall radius "
                             f"(at most {FOLD_STOP_MAX_REACH_MM:g}): not a corner relief.")
        if polar.min() < lo + 0.05 or polar.max() > hi - 0.05:
            raise ValueError(f"fold_stop_deg {s.fold_stop_deg:g}: the bite runs into the limits of its sector ({polar.min():.1f} to {polar.max():.1f} deg "
                             f"in {lo:.1f} to {hi:.1f}): it would end in a step, not on the blade's own edge.")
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
    # both cheeks across the holes, measured the same way (just outboard of the pin line: the cylinders' seams lie
    # on that line and a slab across them came back empty)
    cheek_net = volume(_bool("&", inner, g(box(-BIG, BIG, 0.4, 0.4 + slab, -BIG, BIG)))) / slab
    if not cheek_net > 0:
        raise RuntimeError("clevis (inner): no cheek section at the pin")
    # the finished outer body must still carry its tab around the pin, inboard of the split: half the tab ring at least
    ring = _bool("-", disc(s.tab_radius_mm, -0.5 * tt, 0.5 * tt), disc(0.5 * s.hole_diameter_mm, -BIG, BIG))
    tab_in = volume(_bool("&", outer, g(_bool("&", ring, box(-BIG, BIG, -BIG, -0.5 * s.face_gap_mm, -BIG, BIG)))))
    tab_want = 0.5 * math.pi * (s.tab_radius_mm ** 2 - (0.5 * s.hole_diameter_mm) ** 2) * tt
    if tab_in < 0.5 * tab_want:
        raise RuntimeError(f"tongue (outer): the tab around the pin is missing ({tab_in:.1f} of {tab_want:.1f} mm³ inboard of the split)")
    # and its stop tail beyond the lap radius: the stop is that body's function
    tail_zone = sector(Rt + 0.25 * s.tail_reach_mm, Rt + s.tail_reach_mm, psi_t - dl, psi_t + dl, -0.5 * tt, 0.5 * tt)
    tail_in, tail_want = volume(_bool("&", outer, g(tail_zone))), volume(tail_zone)
    if tail_in < 0.5 * tail_want:
        raise RuntimeError(f"tongue (outer): the stop tail is missing ({tail_in:.1f} of {tail_want:.1f} mm³ beyond the lap radius)")
    # a blended cheek where it leaves the root (the wall radius, inboard): width of its band and its mean thickness
    root_wt = None
    if blended:
        r0, r1, mean = _cheek_span(d, s, fr, scale_of, -Rw)
        root_wt = (r1 - r0, mean)
    meta = {"frame": fr, "design_travel_deg": design_travel, "stop_tail_psi_deg": psi_t,
            # the wall exists only beyond the slot disc, so the tail bears on (reach − radial gap); the lever is
            # taken at mid-reach (0.15 mm inside the face centre)
            "stop_lever_mm": Rt + 0.5 * s.tail_reach_mm, "stop_face_mm2": (s.tail_reach_mm - s.radial_gap_mm) * tt,
            "tail_root_width_mm": 2.0 * s.tab_radius_mm * math.sin(math.radians(dl)), "tail_root_fillet_mm": s.tail_root_fillet_mm,
            "tongue_neck_mm2": float(neck),
            "cheek_net_mm2": float(cheek_net), "cheek_root_wt_mm": root_wt, "skin": s.skin, "zone_points": zone,
            "cheek_band_uv_mm": band, "tab_cut_to": tab_skin,
            "seat": {"radius_mm": s.seat_radius_mm, "land": bool(s.seat_land), **({"cove_mm": s.seat_cove_mm} if s.seat_land else {})} if blended else None,
            "hole_relief": {"chamfer_mm": s.hole_relief_mm, "tongue_straight_bearing_mm": tt - 2.0 * s.hole_relief_mm,
                            "cheek_straight_bearing_mm": s.cheek_mm - s.hole_relief_mm} if s.hole_relief_mm > 0.0 else None,
            "blend": s.blend if blended else None,
            "fold_stop": fold_stop,
            "fill": {"cheek_fill_mm": s.cheek_fill_mm, "tongue_fill_mm": s.tongue_fill_mm, "tongue_arms": n_arms, "tongue_fill_flush": bool(s.tongue_fill_flush), "station_mm": FILL_STATION_MM,
                     "kept_to_an_edge_within_mm": FILL_EDGE_MM} if (s.cheek_fill_mm or s.tongue_fill_mm) else None,
            "fold_relief": {"deg": s.fold_relief_deg, "what": "the outer blade's fold-side shoulder corner cut back by this polar angle; the "
                            "tail's pocket runs as much further. Not the gain in fold: that depends on where along the shoulder "
                            "the first contact lies"} if s.fold_relief_deg > 0.0 else None,
            "face_land": {"radius_mm": s.face_land_mm, "relief_mm": FACE_LAND_RELIEF_MM,
                          "land_area_each_side_mm2": math.pi * (s.face_land_mm ** 2 - (0.5 * s.hole_diameter_mm) ** 2),
                          "axial_gap_outside_the_land_mm": s.axial_gap_mm + FACE_LAND_RELIEF_MM} if s.face_land_mm > 0.0 else None,
            "stub_mm": stub_mm, "axis": b3d.Axis(tuple(P), tuple(n)), "location": loc}
    return {"design": d, "spec": s, "inner": inner, "outer": outer, "hub": hub, "pin": pin, "meta": meta}


def seat_support(joint: dict, element_radius_mm: float, offset_uv_mm: tuple = (0.0, 0.0), slab_mm: float = 0.05, reach_mm: float = 3.0) -> dict:
    """What a round bearing element on the pin (a head, a washer, a retaining ring) finds on each knuckle face, measured
    on the clevis solid: the area of its ring between the hole and its own radius, how much of that ring has cheek
    material up to the knuckle plane (it is supported there), the cheek material that stands above the plane inside
    the ring (the element would land on that instead of on its seat), and the thinnest cheek under the ring.

    ``offset_uv_mm`` moves the element in the hinge plane, as a pin does in its hole clearance. Areas are volumes of
    thin slabs divided by their height: nominal CAD overlap, not a contact area under load."""
    b3d = cad._b3d()
    s, loc = joint["spec"], joint["meta"]["location"]
    T, rh, slot = s.thickness_mm, 0.5 * s.hole_diameter_mm, 0.5 * s.tongue_mm + s.axial_gap_mm
    du, dv = offset_uv_mm

    def ring(w0, w1):
        el = b3d.Pos(du, dv, w0) * b3d.Solid.make_cylinder(element_radius_mm, w1 - w0)
        return _w(_bool("-", el, b3d.Pos(0.0, 0.0, w0 - 1.0) * b3d.Solid.make_cylinder(rh, w1 - w0 + 2.0))).Moved(loc.wrapped)

    def held(w0, w1):
        return volume(_bool("&", joint["inner"], ring(w0, w1)))
    out = {"element_radius_mm": element_radius_mm, "offset_uv_mm": [du, dv]}
    for name, sg in (("plus_w", 1.0), ("minus_w", -1.0)):
        below, above = sorted((sg * (0.5 * T - slab_mm), sg * 0.5 * T)), sorted((sg * 0.5 * T, sg * (0.5 * T + reach_mm)))
        cheek = sorted((sg * slot, sg * 0.5 * T))
        area = volume(ring(*below)) / slab_mm
        # thinnest cheek under the ring: the least material in thin wedges of the ring, over the wedge's own area
        thin = math.inf
        for k in range(24):
            wedge = _bool("&", ring(*cheek), _w(_local(b3d)[2](rh, element_radius_mm + abs(du) + abs(dv) + 0.1, 15.0 * k, 15.0 * (k + 1), -BIG, BIG)).Moved(loc.wrapped))
            a_w = volume(wedge) / (cheek[1] - cheek[0])
            if a_w > 0.05:
                thin = min(thin, volume(_bool("&", joint["inner"], wedge)) / a_w)
        out[name] = {"ring_mm2": area, "supported_mm2": held(*below) / slab_mm, "supported_share": held(*below) / slab_mm / area,
                     "proud_inside_ring_mm3": held(*above), "mean_cheek_thinnest_wedge_mm": thin}
    return out


def outer_at(joint: dict, fold_deg: float, shape=None):
    return (joint["outer"] if shape is None else shape).rotate(joint["meta"]["axis"], float(fold_deg))


def sweep_angles(joint: dict, step_deg: float = 2.0, limit_deg: float | None = None) -> list:
    """The signed poses [deg] ``sweep`` solves before it refines: three behind the open pose, the open pose and the
    fold in ``step_deg`` steps to the limit (the limit itself when the steps reach it)."""
    f = joint["spec"].fold
    limit = joint["meta"]["design_travel_deg"] + 12.0 if limit_deg is None else limit_deg
    return [float(-f * a) for a in (3.0, 2.0, 1.0)] + [0.0] + [float(f * a) for a in np.arange(step_deg, limit + 1e-9, step_deg)]


def sweep(joint: dict, step_deg: float = 2.0, limit_deg: float | None = None, others: tuple = (),
          stop_at_contact: bool = False, precomputed: dict | None = None) -> dict:
    """Solid interference of the outer body with the inner body (and ``others``) through the fold, both directions.

    A pose is blocked when a body overlaps **or the pose is unresolved** (``contact`` returns None). The free range
    ends at the first blocked pose, and the refinement treats an unresolved pose as blocked too, so a kernel failure
    can shorten the reported range and never extend it. Unresolved poses are listed in ``failed_poses_deg``.

    The overlap just behind the open pose is the stop engaging: it is reported as the stop, not as interference,
    and only when it lies where the tail meets its wall (``stop_contact_*``).

    ``stop_at_contact``: the fold poses are solved only up to the first blocked one (the rows end there). The free
    range is the same; poses that cannot be reached are not solved.

    ``precomputed``: {signed pose [deg]: overlap volumes in the order (inner, *others)} for every pose of
    ``sweep_angles`` (solved elsewhere, e.g. in parallel, with ``contact``). They are used as they are; a planned
    pose that is missing is an error, and the refinement poses are still solved here."""
    s, f = joint["spec"], joint["spec"].fold
    limit = joint["meta"]["design_travel_deg"] + 12.0 if limit_deg is None else limit_deg
    bodies = [("inner", joint["inner"])] + list(others)
    failed, v_outer = [], volume(joint["outer"])

    planned = None if precomputed is None else {round(float(a), 9) for a in sweep_angles(joint, step_deg, limit_deg)}

    def at(a):
        key = round(float(a), 9)
        if planned is not None and key in planned:
            if key not in {round(float(k), 9) for k in precomputed}:
                raise KeyError(f"The precomputed sweep has no pose at {a:g} deg: a missing pose is not a clear one.")
            vols = list(next(v for k, v in precomputed.items() if round(float(k), 9) == key))
            if len(vols) != len(bodies):
                raise ValueError("A precomputed pose does not have one overlap per body.")
        else:
            vols = [contact(outer_at(joint, a), b, v_outer) for _, b in bodies]
        if any(v is None for v in vols):
            failed.append(float(a))
        return vols
    back = [[float(-f * a)] + at(-f * a) for a in (3.0, 2.0, 1.0)]
    opened = [0.0] + at(0.0)
    fold_rows = []
    for a in np.arange(step_deg, limit + 1e-9, step_deg):
        fold_rows.append([float(f * a)] + at(f * a))
        if stop_at_contact and blocked(fold_rows[-1][1:]):
            break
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


def sweep_to_contact(joint: dict, step_deg: float = 2.0, others: tuple = ()) -> dict:
    """``sweep`` up to the first contact, looked for up to 60 deg past the default window: a specimen with a print
    flat cut along its fold-side edge folds well past the law's angle. One pass; no pose past the first blocked one
    is solved."""
    return sweep(joint, step_deg, limit_deg=joint["meta"]["design_travel_deg"] + 72.0, others=others, stop_at_contact=True)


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


def loads(joint: dict, rpm: float, thrust_n: float = 0.0, drag_n: float = 0.0, aero_radius_mm: float | None = None, *,
          aero_force_n=None, aero_moment_nmm=None) -> dict:
    """Free body of the outer blade about the pin point at one speed (rigid, frictionless pin):

    - centrifugal field Ω²(x, y, 0) dm of its own mass (from the solid);
    - optional aerodynamic resultants on the outer blade at ``aero_radius``: thrust along +z, drag along +x
      (drag pushes the blade backward), both on the span line through the pin's height: a lumped load with no
      torsion; or
    - the complete aerodynamic resultant: ``aero_force_n`` (x, y, z) and ``aero_moment_nmm`` **about the pin point**
      (``rotor_family.outer_aero_resultant``: each annulus at its own aerodynamic centre, pitching moment
      included). The vectors of every term and the equilibrium residuals are then returned too;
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
    full = aero_force_n is not None or aero_moment_nmm is not None
    if full:
        if aero_force_n is None or aero_moment_nmm is None or thrust_n or drag_n or aero_radius_mm is not None:
            raise ValueError("A complete aerodynamic resultant is a force and its moment about the pin point, with no lumped load beside it.")
        F_a, M_a = np.asarray(aero_force_n, dtype=float), np.asarray(aero_moment_nmm, dtype=float)
        thrust_n, drag_n = float(F_a[2]), float(F_a[0])
    elif thrust_n or drag_n:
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
    M_pin = -(M + np.cross(-lever * np.asarray(fr["e2"], dtype=float), F_stop))
    M_pin = M_pin - (M_pin @ n) * n if seating > 0 else M_pin
    out = {"rpm": rpm, "aero_included": bool(full or thrust_n or drag_n), "outer_mass_g": o.mass_g, "outer_cg_mm": list(o.cg_mm),
           "cf_force_n": float(np.linalg.norm(cf["force_n"])), "cf_about_axis_nmm": cf["about_axis_nmm"],
           "moment_about_axis_nmm": about, "seating_moment_nmm": seating, "seated": bool(seating > 0.0),
           "stop_force_n": f_stop, "stop_lever_mm": lever, "pin_force_n": F_pin.tolist(),
           "pin_force_inplane_n": float(np.linalg.norm(F_pin - (F_pin @ n) * n)), "pin_axial_force_n": float(F_pin @ n),
           "pin_couple_nmm": float(np.linalg.norm(M_pin)), "thrust_n": thrust_n, "drag_n": drag_n}
    if full:
        e2 = np.asarray(fr["e2"], dtype=float)
        M_stop = np.cross(-lever * e2, F_stop)
        out.update({
            "cf_force_vector_n": cf["force_n"].tolist(), "cf_moment_about_pin_nmm": cf["moment_nmm"].tolist(),
            "aero_force_n": F_a.tolist(), "aero_moment_about_pin_nmm": M_a.tolist(), "stop_force_vector_n": F_stop.tolist(),
            "pin_moment_nmm": M_pin.tolist(),
            # the pin couple in the hinge frame: about the chord axis (flap bending), about the span axis (torsion of the
            # blade in its joint) and about the pin axis (only when the blade is not seated: nothing carries it)
            "pin_couple_about_chord_nmm": float(M_pin @ e1), "pin_couple_about_span_nmm": float(M_pin @ e2),
            "pin_couple_about_pin_axis_nmm": float(M_pin @ n),
            "equilibrium_residual_force_n": float(np.linalg.norm(cf["force_n"] + F_a + F_stop + F_pin)),
            # the moment balance taken again about the shaft axis origin, with the centrifugal moment computed there from
            # the solid's second moments: it checks the transfer of every moment to the pin point, not only the closure
            "equilibrium_residual_moment_nmm": float(np.linalg.norm(
                centrifugal_moment(S[:2], float(J[2, 0]), float(J[2, 1]), np.zeros(3), n, rpm)["moment_nmm"] + M_a + np.cross(P, F_a)
                + np.cross(P - lever * e2, F_stop) + np.cross(P, F_pin) + M_pin)) if seating > 0 else None,
            "unbalanced_about_pin_axis_nmm": 0.0 if seating > 0 else about})
    return out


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
    # one cheek at its root, as a plate: flat plates have their width and thickness; a blended cheek is thicker in
    # the middle than at its edges, and the width of its band with its mean thickness is used
    root_w, root_t = (width, tc) if meta.get("cheek_root_wt_mm") is None else meta["cheek_root_wt_mm"]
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
        ("net_cheeks", "Net kesit (iki yanak)", P / meta["cheek_net_mm2"], mat["tensile_xy_mpa"]),
        ("cheek_root", "Yanak kökü (çekme + yüz temasıyla eğilme)",
         P / (2.0 * root_w * root_t) + 6.0 * face * (Rt + s.wall_radius_mm) / (root_w * root_t * root_t), mat["tensile_xy_mpa"]),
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


def outer_played(joint: dict, tilt: tuple = (0.0, 0.0), shift_w_mm: float = 0.0, shape=None, shift_uv_mm: tuple = (0.0, 0.0)):
    """The outer body (or ``shape``) with the joint's play taken up, before folding: rocked about the hinge-frame u
    and v axes [deg], moved along the pin, and moved in the hinge plane (the pin's float in its holes)."""
    b3d = cad._b3d()
    fr = joint["meta"]["frame"]
    P = tuple(fr["P"])
    o = joint["outer"] if shape is None else shape
    if tilt[0]:
        o = o.rotate(b3d.Axis(P, tuple(fr["e1"])), tilt[0])
    if tilt[1]:
        o = o.rotate(b3d.Axis(P, tuple(fr["e2"])), tilt[1])
    move = shift_w_mm * fr["n"] + shift_uv_mm[0] * fr["e1"] + shift_uv_mm[1] * fr["e2"]
    if np.any(move):
        o = o.translate(b3d.Vector(*move))
    return o


def play_footprint(joint: dict) -> np.ndarray:
    """Points (u, v) of the tongue, in its own open-pose coordinates, that lie under a cheek or under the pocket's
    roof **at some angle of the fold**: the set over which the axial gap bounds a pose that is held through the
    whole fold. Outboard of the split the tongue layer fills the lap circle across the blade; inboard it is the tab
    and the stop tail. Open, the cheeks cover only part of it (their clip, or their band when blended); folding
    turns the rest under them, so the cheeks' own outline does not limit this set. Polar grid (0.16 mm, 1 deg)."""
    s, fr = joint["spec"], joint["meta"]["frame"]
    Rt, tail = s.lap_radius_mm, s.lap_radius_mm + s.tail_reach_mm
    radii = np.unique(np.concatenate([np.linspace(0.0, tail, 140), [Rt, s.tab_radius_mm]]))
    r, t = np.meshgrid(radii, np.radians(np.arange(0.0, 360.0, 1.0)))
    u, v = (r * np.cos(t)).ravel(), (r * np.sin(t)).ravel()
    rr = np.hypot(u, v)
    in_tail = np.abs(np.degrees(np.arctan2(u, -v))) <= s.tail_half_angle_deg     # about the inboard span line
    tongue = (u >= -fr["to_le_mm"]) & (u <= fr["to_te_mm"]) & (((v >= 0.0) & (rr <= Rt)) | (rr <= s.tab_radius_mm))
    keep = tongue | in_tail
    return np.column_stack([u[keep], v[keep]])


def admissible_play(joint: dict, fraction: float = 0.95) -> dict:
    """Extreme poses that the joint's clearances allow **together**, by name.

    Along the pin a point (u, v) of the tongue moves by w + rx·v − ry·u (axial float w, rocking rx about u and ry
    about v). A pose is admissible while that stays inside the axial gap at every point of the tongue that comes
    under a cheek anywhere in the fold (``play_footprint``): the pose is one the joint can hold through the whole
    fold. The single maxima cannot simply be added: full axial float leaves no rocking.
    Each of the 26 sign combinations of (w, rx, ry) is scaled to that boundary, times ``fraction`` so the faces stay
    just clear. The radial float of the pin in its holes (tongue hole and cheek holes together: one diametral
    clearance) is independent of those and is added in four in-plane directions, alone and with each rocking sign."""
    s, m = joint["spec"], joint["meta"]
    fr, gap, rho = m["frame"], s.axial_gap_mm, s.hole_clearance_mm
    u0, u1 = -min(s.lap_radius_mm, fr["to_le_mm"]), min(s.lap_radius_mm, fr["to_te_mm"])
    Rt = s.lap_radius_mm
    pu, pv = play_footprint(joint).T
    out = {"nominal": {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": (0.0, 0.0)}}
    signs = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
    for a, b, c in signs:
        # unit direction in (w [mm], rx [rad], ry [rad]) with comparable parts: gap, gap / Rt, gap / half width
        w, rx, ry = a * gap, b * gap / Rt, c * gap / (0.5 * (u1 - u0))
        k = fraction * gap / float(np.abs(w + rx * pv - ry * pu).max())
        out[f"w{a:+d} rx{b:+d} ry{c:+d}"] = {"tilt": (math.degrees(k * rx), math.degrees(k * ry)), "shift_w_mm": k * w,
                                             "shift_uv_mm": (0.0, 0.0)}
    for name, uv in (("+u", (rho, 0.0)), ("-u", (-rho, 0.0)), ("+v", (0.0, rho)), ("-v", (0.0, -rho))):
        out[f"radial {name}"] = {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": uv}
        for b in (-1, 1):
            base = out[f"w+0 rx{b:+d} ry+0"]
            out[f"radial {name}, rx{b:+d}"] = {**base, "shift_uv_mm": uv}
    return out


def path_check(joint: dict, poses: dict, angles, extra: tuple = ()) -> dict:
    """The assembled joint along the fold path with play: for each pose and each fold angle [deg, magnitudes] the
    overlap of the whole outer body, tongue, tab and tail included, with the inner body and with ``extra`` bodies
    (pin, clip, hub, the other blade). Nothing is left out here, so a pose in which the tongue binds between the
    cheeks or on the pin shows as an overlap. None is an unresolved pose."""
    f, v_outer = joint["spec"].fold, volume(joint["outer"])
    bodies = [("inner", joint["inner"])] + list(extra)
    out = {}
    for name, pose in poses.items():
        played = outer_played(joint, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"])
        rows = [[float(a)] + [contact(outer_at(joint, f * a, played), b, v_outer) for _, b in bodies] for a in angles]
        out[name] = {"pose": pose, "rows": rows, "blocked_at_deg": [r[0] for r in rows if blocked(r[1:])]}
    return {"names": [n for n, _ in bodies], "poses": out}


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
    """Free fold with the joint's play taken up. For each case (name → (tilt, shift), or a pose of
    ``admissible_play``) the blade bodies
    (``blade_only``) are checked against the whole inner body from the nominal limit downward, in ``step_deg``
    steps: the first pose that is neither overlapping nor unresolved is that case's limit (None: still blocked
    ``back_deg`` below the nominal limit)."""
    f, bare, out = joint["spec"].fold, blade_only(joint), {}
    v_bare = volume(bare)
    for name, case in cases.items():
        pose = case if isinstance(case, dict) else {"tilt": case[0], "shift_w_mm": case[1], "shift_uv_mm": (0.0, 0.0)}
        played = outer_played(joint, pose["tilt"], pose["shift_w_mm"], shape=bare, shift_uv_mm=pose["shift_uv_mm"])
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


def specimen(d: PrototypeDesign, spec: ClevisSpec, stub_mm: tuple = SPECIMEN_STUB_MM, tongue_flat: str = "fold_side",
             clevis_flat: str = "fold_side") -> dict:
    """The short test joint with its fixtures, as two printable parts.

    - Clevis part: the knuckle, 12 mm of blade inboard of the root block, and a clamp block on the cut end with a
      Ø3.2 hole for a tension pull. It is cut flat just inside the fold-side edge line, so it prints standing on
      that face: the slot is then vertical and needs no support, and the layers run along the span.
    - Tongue part: the tongue, 14 mm of blade outboard of the shoulder, and a load tab with a Ø3.2 hole on the span
      line through the pin. With plates it is cut flat at the tongue's lower face and prints flat. With the blended
      skin it keeps its whole section and stands on the same edge flat as the clevis.

    ``stub_mm``: (inboard, outboard) blade lengths kept; the issued kits use the default.

    ``tongue_flat`` (blended skin): "fold_side", as issued, cuts the tongue part's print flat at the fold-side edge like
    the clevis's. That flat removes the edge that ends the rotor's fold, so the issued specimen folds further than the
    rotor. "far_side" cuts the tongue's flat at the other edge instead (about the same depth, from that edge at the
    stub's outboard end, so the flat runs the length of the part): its fold-side edge is the blade's own, and the
    result also holds ``edge_gauge``, the piece of the clevis that the clevis's flat cut off (within the wall radius plus
    3 mm), as a separate body to lay on that flat when the fold end is to be the rotor's.

    ``clevis_flat`` (blended skin, only with the tongue's flat at the far side): "far_side" cuts the clevis's flat at the far
    edge as well, measured where that edge lies nearest the hinge line along the part. The clevis then keeps its fold-side
    edge, the nose that a folded-position stop's facet is cut on included: both faces of that stop are on the two assembled
    parts, and no gauge is made. Both parts stand on their far flats. What the far flat takes off the clevis is the far
    edge along its length (a wedge of the pocket's break-out and of a cheek that reaches that edge included). The meta's
    ``edge_u_mm`` stays the fold-side line the issued layout cuts at; ``clevis_edge_u_mm`` is where this clevis is cut.

    The fold-side cut touches neither the cheeks, the tongue, the stop nor the hole. The far-side cut does trim the
    tongue: it takes the thin far-edge wedge of the outer part off along its whole length, the tongue's inside the lap
    radius included (the rotor has it), and is refused if it would come within a hole diameter of the bore. Its place
    is read from the kernel's bounding box of the stub's last millimetre, which is loose by about a tenth. The fixtures
    sit on the cut ends, away from the knuckle, so they do not brace it or limit the fold."""
    _specimen_layout(spec, tongue_flat, clevis_flat)
    b3d = cad._b3d()
    j = build(d, spec, stub_mm=stub_mm)
    s, fr = spec, j["meta"]["frame"]
    disc, box, _ = _local(b3d)
    g = lambda shape: _w(shape).Moved(j["meta"]["location"].wrapped)            # noqa: E731
    a, b, T, tt, Rw = fr["to_le_mm"], fr["to_te_mm"], s.thickness_mm, s.tongue_mm, s.wall_radius_mm
    v_in, v_out = -(Rw + s.root_length_mm + stub_mm[0]), Rw + stub_mm[1]
    # the print flat: the plates' clipped edge, or 1.5 mm cut off the blended section's edge (specimen only: the
    # rounded edge would give no face to stand on; the cheeks begin further in than that)
    clip = s.edge_clip_mm if s.skin == "plates" else max(s.edge_clip_mm, 1.5)
    edge = -(a - clip) if s.fold > 0 else (b - clip)
    base = box(edge, BIG, -BIG, BIG, -BIG, BIG) if s.fold > 0 else box(-BIG, edge, -BIG, BIG, -BIG, BIG)
    far_c, base_c, u0, u1 = None, base, *sorted((edge, (b - 1.0) if s.fold > 0 else -(a - 1.0)))
    if clevis_flat == "far_side":
        # as for the tongue below: the far edge is not the hinge station's along the part, so the cut is measured from the
        # edge where it lies nearest the hinge line, at the two ends of the stub (the root's end and the wall circle's)
        back = j["meta"]["location"].inverse()
        ends = [(back * b3d.Compound(_bool("&", j["inner"], g(box(-BIG, BIG, v0, v0 + 1.0, -BIG, BIG))))).bounding_box() for v0 in (v_in, -Rw - 1.0)]
        far_c = (min([b] + [e.max.X for e in ends]) - clip) if s.fold > 0 else -(min([a] + [-e.min.X for e in ends]) - clip)
        if abs(far_c) - 0.5 * s.hole_diameter_mm < s.hole_diameter_mm or abs(far_c) < s.seat_radius_mm + 0.5:
            raise ValueError("clevis_flat 'far_side': the flat would come within a hole diameter of the pin hole, or into the seat, on this blade.")
        base_c = box(-BIG, far_c, -BIG, BIG, -BIG, BIG) if s.fold > 0 else box(far_c, BIG, -BIG, BIG, -BIG, BIG)
        u0, u1 = sorted((far_c, -(a - 1.0) if s.fold > 0 else (b - 1.0)))
    clamp = _bool("-", box(u0, u1, v_in - CLAMP_MM, v_in, -0.5 * T, 0.5 * T),
                  (b3d.Pos(0.5 * (u0 + u1), v_in - 0.5 * CLAMP_MM, -BIG) * b3d.Solid.make_cylinder(0.5 * TAB_HOLE_MM, 2 * BIG)))
    inner = _solid(_bool("&", _bool("+", j["inner"], g(clamp)), g(base_c)), "clevis specimen")
    w, length, t = TAB_MM
    lever = v_out + 0.5 * length
    hole = b3d.Pos(0.0, lever, -BIG) * b3d.Solid.make_cylinder(0.5 * TAB_HOLE_MM, 2 * BIG)
    if s.skin == "blended":
        # the thickened section has no flat face to lie on, and cutting one at the tongue's lower face would take
        # away the lower half of the outer blade's root: the tongue part stands on the same edge flat as the clevis,
        # and its tab reaches that flat so that it stands on the bed too
        if tongue_flat == "far_side":
            # the same cut at the other edge: the fold-side edge stays the blade's own. The far edge is not the hinge station's:
            # a swept edge runs inboard of it along the stub, so the cut is measured from the edge at the stub's outboard end.
            # Measured from the hinge station it missed the blade altogether and the part stood on its tab alone.
            end = (j["meta"]["location"].inverse() * b3d.Compound(_bool("&", j["outer"], g(box(-BIG, BIG, v_out - 1.0, v_out, -BIG, BIG))))).bounding_box()
            far = (min(b, end.max.X) - clip) if s.fold > 0 else -(min(a, -end.min.X) - clip)
            if abs(far) - 0.5 * s.hole_diameter_mm < s.hole_diameter_mm:
                raise ValueError("tongue_flat 'far_side': the flat would come within a hole diameter of the pin hole on this blade.")
            ta, tb = sorted((far, -0.5 * w if s.fold > 0 else 0.5 * w))
            base_t = box(-BIG, far, -BIG, BIG, -BIG, BIG) if s.fold > 0 else box(far, BIG, -BIG, BIG, -BIG, BIG)
            print_base = "far-side edge face (both parts)" if clevis_flat == "far_side" else "fold-side edge face (clevis), far-side edge face (tongue)"
        else:
            far, base_t = None, base
            ta, tb = sorted((edge, 0.5 * w if s.fold > 0 else -0.5 * w))
            print_base = "fold-side edge face (both parts)"
        tab = _bool("-", box(ta, tb, v_out - 1.0, v_out + length, -0.5 * tt, -0.5 * tt + t), hole)
        outer = _solid(_bool("&", _bool("+", j["outer"], g(tab)), g(base_t)), "tongue specimen")
    else:
        tab = _bool("-", box(-0.5 * w, 0.5 * w, v_out - 1.0, v_out + length, -0.5 * tt, -0.5 * tt + t), hole)
        floor = box(-BIG, BIG, -BIG, BIG, -0.5 * tt, BIG)
        outer = _solid(_bool("&", _bool("+", j["outer"], g(tab)), g(floor)), "tongue specimen")
        print_base = "fold-side edge face (clevis), tongue lower face (tongue)"
    gauge = None
    if s.skin == "blended" and tongue_flat == "far_side" and clevis_flat == "fold_side":
        # what the clevis's flat cut off, around the knuckle: the edge the folding blade's shoulder meets on the rotor
        off = box(-BIG, edge, -BIG, BIG, -BIG, BIG) if s.fold > 0 else box(edge, BIG, -BIG, BIG, -BIG, BIG)
        gauge = b3d.Compound(_bool("&", _bool("&", j["inner"], g(off)), g(disc(Rw + 3.0, -BIG, BIG))))
    meta = {**j["meta"], "tab_lever_mm": float(lever), "clamp_hole_to_pin_mm": float(-(v_in - 0.5 * CLAMP_MM)),
            "print_base": print_base, "edge_u_mm": float(edge), "tongue_flat": tongue_flat if s.skin == "blended" else None,
            "tongue_edge_u_mm": None if s.skin != "blended" or tongue_flat != "far_side" else float(far),
            "clevis_flat": clevis_flat if s.skin == "blended" else None, "clevis_edge_u_mm": None if far_c is None else float(far_c)}
    return {**j, "inner": inner, "outer": outer, "edge_gauge": gauge, "meta": meta}


def _specimen_layout(spec: ClevisSpec, tongue_flat: str, clevis_flat: str) -> None:
    """Refuse a specimen layout that does not exist: each flat at the fold side or the far side, the clevis's at the far
    side only on a blended joint whose tongue's flat is there too (otherwise the two parts would stand on opposite edges
    with the clevis's nose kept but the tongue's edge cut)."""
    if tongue_flat not in ("fold_side", "far_side"):
        raise ValueError("tongue_flat: 'fold_side' or 'far_side'.")
    if clevis_flat not in ("fold_side", "far_side"):
        raise ValueError("clevis_flat: 'fold_side' or 'far_side'.")
    if clevis_flat == "far_side" and (tongue_flat != "far_side" or spec.skin != "blended"):
        raise ValueError("clevis_flat 'far_side': only on a blended joint, together with tongue_flat 'far_side'.")


def _print_turn_deg(spec: ClevisSpec, part: str) -> float:
    """Rotation about the hinge-frame span axis v that brings a specimen part into its print pose (0: printed as it
    is modelled). On its edge: the edge face (normal ∓u) goes down, so −u (forward fold) or +u becomes −z."""
    on_edge = part == "clevis" or (part == "tongue" and spec.skin == "blended")
    return (-90.0 if spec.fold > 0 else 90.0) if on_edge else 0.0


def print_layer_axes(spec: ClevisSpec, tongue_flat: str = "fold_side", clevis_flat: str = "fold_side") -> dict:
    """For each printed body, the hinge-frame direction of the bed normal, i.e. the direction along which its layers
    stack: {part: {axis (0 u, 1 v, 2 w), bed_normal_hinge, turn_about_v_deg}}. Derived from the print transform that
    ``print_oriented`` applies, so a material frame built from this follows the real print. The pin prints upright,
    its head on the bed: its layers stack along the pin axis w. ``tongue_flat``: the specimen layout (``specimen``); a
    blended tongue cut flat at the far edge stands on that edge, so its bed normal is the opposite one on the same line;
    so does a clevis cut flat there (``clevis_flat``)."""
    _specimen_layout(spec, tongue_flat, clevis_flat)
    out = {}
    for part in ("clevis", "tongue", "pin"):
        deg = _print_turn_deg(spec, part)
        if spec.skin == "blended" and ((part == "tongue" and tongue_flat == "far_side") or (part == "clevis" and clevis_flat == "far_side")):
            deg = -deg                                   # print_oriented: the same turn and then half a turn more
        th = math.radians(deg)
        # R_y(th): (x, y, z) -> (x cos + z sin, y, -x sin + z cos); the bed normal is the vector it turns into +z
        n = [round(-math.sin(th), 12) + 0.0, 0.0, round(math.cos(th), 12) + 0.0]
        out[part] = {"axis": int(np.argmax(np.abs(n))), "bed_normal_hinge": n, "turn_about_v_deg": deg}
    return out


def print_oriented(sp: dict) -> tuple:
    """The two specimen parts in their print frames (z up, on the bed, x, y ≥ 0): the clevis standing on its
    fold-side edge face; the tongue lying on its lower tongue face (plates) or standing on the same edge flat
    (blended). The rotations are ``_print_turn_deg``; ``print_layer_axes`` states the layer directions they give."""
    b3d = cad._b3d()
    s, fr = sp["spec"], sp["meta"]["frame"]
    back = sp["meta"]["location"].inverse()                 # blade frame → hinge frame (u, v, w)
    inner, outer = back * sp["inner"], back * sp["outer"]
    inner = inner.rotate(b3d.Axis.Y, _print_turn_deg(s, "clevis")) if _print_turn_deg(s, "clevis") else inner
    outer = outer.rotate(b3d.Axis.Y, _print_turn_deg(s, "tongue")) if _print_turn_deg(s, "tongue") else outer
    if sp["meta"].get("tongue_flat") == "far_side":         # its flat is at the other edge: the same layer axis, turned over
        outer = outer.rotate(b3d.Axis.Y, 180.0)
    if sp["meta"].get("clevis_flat") == "far_side":
        inner = inner.rotate(b3d.Axis.Y, 180.0)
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
