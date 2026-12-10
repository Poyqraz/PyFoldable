"""B-rep solids of the prototype (build123d / OpenCASCADE; millimetres; frame and planes in ``design``).

Construction, one design:

- aerodynamic bodies: the catalog profile resampled (cosine spacing), the trailing edge thickened to the printable
  minimum (``PrintModel.min_te_thickness_mm``; a new section identity), placed on the quarter-chord line with the
  linear chord/twist of the stations and lofted. Proximal: hub → joint plane y = r_j at z 0. Distal: r_j + face gap
  → tip, translated by δ along z. Outside the analysis span (hub → first station, last station → tip) the section is
  the nearest station's (the root chord tapers to 55 % at the hub): placeholders, not analysed geometry.
- lugs: one boss per segment, a disk of radius R_b about the pin, in that segment's lug band (``lug_bands_mm``),
  with 0.4 mm edge rounds on the free circular edges; fused to its body.
- swept reliefs: the proximal is cleared above its lug band and the distal below its lug band inside the relief
  radius R_b + c_r about the pin, so either boss turns over the other through the whole travel; spot faces clear
  the washers/head/clip.
- open stop: the distal nose (ahead of the pin, outside the relief radius, joint plane y ≥ r_j) reaches down to the
  proximal lug band and seats flat on the proximal pad (y ≤ r_j). Contact normal is spanwise, so the seat is a flat
  face pair; under forward rotation the nose moves inboard onto the pad.
- hole Ø(pin + clearance) through both bosses with 0.4 mm entry chamfers.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .design import STOP_TIE_REACH, PrototypeDesign

EDGE_ROUND_MM = 0.4
HOLE_CHAMFER_MM = 0.4
SPOT_CLEAR_MM = 0.3


def _b3d():
    try:
        import build123d as b3d
    except ImportError as exc:                              # pragma: no cover - exercised without the extra
        raise RuntimeError("CAD needs the optional extra: pip install -e '.[cad]'") from exc
    return b3d


def stacking(d: PrototypeDesign, radius_mm: float) -> tuple:
    """(pivot, x0, z0): the chord fraction a section is twisted about and where that point sits in the blade frame
    [mm]. One catalog profile: the quarter chord on the pitch axis. Spanwise sections: the leading edge, placed by
    the planform's rows (linear in radius, held constant beyond the first and last row)."""
    rows = d.planform.sections
    if not rows:
        return 0.25, 0.0, 0.0
    r = [s[0] for s in rows]
    return 0.0, float(np.interp(radius_mm, r, [s[1] for s in rows])), float(np.interp(radius_mm, r, [s[2] for s in rows]))


def quarter_chord(d: PrototypeDesign, radius_mm: float) -> tuple:
    """(x, z) of the section's quarter-chord point in the blade frame [mm]: (0, 0) for a catalog-profile blade."""
    pivot, x0, z0 = stacking(d, radius_mm)
    chord, twist = d.section(radius_mm)
    X, b = (0.25 - pivot) * chord, math.radians(twist)
    return x0 + X * math.cos(b), z0 - X * math.sin(b)


def base_profile(d: PrototypeDesign, n_side: int = 48, radius_mm: float | None = None) -> np.ndarray:
    """The blade's normalised section before any print change: the catalog profile, or the planform's own section at
    ``radius_mm`` (the rows share their chord stations, so they are blended point by point)."""
    from pyfoldable.visualization.blade_surface import resample_profile
    rows = d.planform.sections
    if not rows:
        from pyfoldable.core.profile_catalog import load_project_airfoil
        return resample_profile(load_project_airfoil(d.planform.profile_id).coordinates, n_side).copy()
    if radius_mm is None:
        raise ValueError("This blade's section changes along the span: its radius must be given, a chord alone does not name it.")
    r = [s[0] for s in rows]
    k = int(np.clip(np.searchsorted(r, radius_mm) - 1, 0, len(r) - 2))
    w = float(np.clip((radius_mm - r[k]) / (r[k + 1] - r[k]), 0.0, 1.0))
    prof = (1.0 - w) * np.asarray(rows[k][3], dtype=float) + w * np.asarray(rows[k + 1][3], dtype=float)
    return prof if len(prof) == 2 * n_side - 1 else resample_profile(prof, n_side).copy()


def printable_profile(d: PrototypeDesign, chord_mm: float, n_side: int = 48, radius_mm: float | None = None) -> np.ndarray:
    """Normalised (x/c, z/c) Selig-order section with the trailing edge thickened to the printable minimum by a
    smooth ramp from ``te_blend_start`` (symmetric about the camber line). ``radius_mm`` selects the section of a
    blade whose sections change along the span (``Planform.sections``); it is ignored otherwise."""
    prof = base_profile(d, n_side, radius_mm)
    up, lo = slice(0, n_side), slice(n_side - 1, 2 * n_side - 1)
    te_now = prof[0, 1] - prof[-1, 1]
    add = max(0.0, d.print_model.min_te_thickness_mm / chord_mm - te_now) / 2.0
    x0 = d.print_model.te_blend_start
    ramp = np.clip((prof[:, 0] - x0) / (1.0 - x0), 0.0, 1.0) ** 2
    prof[up, 1] += add * ramp[up]
    prof[lo, 1] -= add * ramp[lo]
    prof[n_side - 1, 1] = prof[n_side - 1, 1]               # leading edge untouched (ramp 0 there)
    return prof


def section_points(d: PrototypeDesign, radius_mm: float, z_offset_mm: float = 0.0, chord_mm=None,
                   n_side: int = 48) -> np.ndarray:
    chord, twist = d.section(radius_mm)
    chord = chord if chord_mm is None else chord_mm
    prof = printable_profile(d, chord, n_side, radius_mm)
    pivot, x0, z0 = stacking(d, radius_mm)
    X, Z = (prof[:, 0] - pivot) * chord, prof[:, 1] * chord
    b = math.radians(twist)
    c, s = math.cos(b), math.sin(b)
    return np.column_stack([x0 + X * c + Z * s, np.full(len(prof), radius_mm), z0 - X * s + Z * c + z_offset_mm])


def _wire(pts, parameters=None):
    b3d = _b3d()
    v = [b3d.Vector(*map(float, p)) for p in pts]
    return b3d.Wire([b3d.Edge.make_spline(v, parameters=parameters), b3d.Edge.make_line(v[-1], v[0])])


def _loft(d: PrototypeDesign, radii, z_offset, chord_of=None):
    """Loft through the section splines. All sections share the first section's chord-length parameters, so their
    knot vectors coincide; per-section knots (the trailing-edge thickening varies with chord) merged into a skin of
    ~1700 poles that CAD tools such as SolidWorks drop on STEP import. The splines still pass through every point."""
    b3d = _b3d()
    secs = [section_points(d, r, z_offset, None if chord_of is None else chord_of(r)) for r in radii]
    t = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(secs[0], axis=0), axis=1))])
    params = [float(x) for x in t / t[-1]]
    return b3d.Solid.make_loft([_wire(s, params) for s in secs], ruled=False)


def _radii(d: PrototypeDesign, r0, r1, step=4.0):
    """Evenly spaced loft sections (about ``step`` apart, at least four per hinge-zone half-width). The planform is
    linear between stations, so dense even sampling represents it (a station kink is rounded over one spacing);
    irregular station + grid spacing with steep twist gradients made OCC booleans of the spline loft with the bosses
    fail silently (empty intersection)."""
    p = d.planform
    if p.hinge_zone_mm > 0:
        step = min(step, p.hinge_zone_mm / 4.0, (p.hinge_zone_outboard_mm or p.hinge_zone_mm) / 4.0)
    return [float(r) for r in np.linspace(r0, r1, max(2, int(math.ceil((r1 - r0) / step)) + 1))]


def _single(shape, what):
    solids = shape.solids()
    if len(solids) != 1:
        raise RuntimeError(f"{what}: expected one solid, got {len(solids)}")
    s = solids[0]
    if not s.is_valid():
        raise RuntimeError(f"{what}: invalid solid")
    return s


@dataclass
class Parts:
    design: PrototypeDesign
    proximal: object                 # one proximal segment with hub sector (blade 1)
    distal: object                   # distal segment, deployed (fold 0)
    hardware: dict                   # name -> solid (pin, head included in pin; washers; clip), fixed on the axis
    pin_axis: tuple                  # (x, y) of the pin axis in mm
    meta: dict = field(default_factory=dict)

    def distal_at(self, fold_deg: float):
        b3d = _b3d()
        x, y = self.pin_axis
        return self.distal.rotate(b3d.Axis((x, y, 0.0), (0.0, 0.0, 1.0)), fold_deg)


def _boss(b3d, x, y, z0, z1, r):
    cyl = b3d.Pos(x, y, z0) * b3d.Cylinder(r, z1 - z0, align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN))
    return b3d.fillet(cyl.edges().filter_by(b3d.GeomType.CIRCLE), EDGE_ROUND_MM)


def _zcyl(b3d, x, y, z0, z1, r):
    return b3d.Pos(x, y, z0) * b3d.Cylinder(r, z1 - z0, align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN))


def _hole(b3d, x, y, z0, z1, r):
    h = _zcyl(b3d, x, y, z0 - 1.0, z1 + 1.0, r)
    for z, up in ((z0, True), (z1, False)):                 # 45° entry chamfers at both lug faces
        cone = b3d.Solid.make_cone(r + HOLE_CHAMFER_MM, r, HOLE_CHAMFER_MM,
                                   b3d.Plane((x, y, z), z_dir=(0, 0, 1) if up else (0, 0, -1)))
        h = h + cone
    return h


def _box(b3d, x0, x1, y0, y1, z0, z1):
    return b3d.Pos(x0, y0, z0) * b3d.Box(x1 - x0, y1 - y0, z1 - z0, align=(b3d.Align.MIN,) * 3)


def _root_section(b3d, body, box, eps=0.02):
    """Section through which a stop block (the box that carries the stop face) is fused to everything else: the part
    of the box's boundary that lies inside ``body`` (the segment with any tie, without the box), measured with a
    thin shell around the box. All the stop load crosses it. The area sums faces of different orientation, so it is
    an upper bound on the weakest section: a small value shows a weak root, a large one does not prove a strong
    one. Returns the patch (area, centroid, bounding extents) and the box, for ``strength``."""
    x0, x1, y0, y1, z0, z1 = box
    shell = _box(b3d, x0 - eps, x1 + eps, y0 - eps, y1 + eps, z0 - eps, z1 + eps) - _box(b3d, *box)
    s = body & shell
    out = {"area_mm2": 0.0, "centroid_mm": [0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)],
           "extent_mm": [0.0, 0.0, 0.0], "box_mm": [float(v) for v in box]}
    if s is None or s.volume < 1e-9:
        return out
    bb, c = s.bounding_box(), s.center(b3d.CenterOf.MASS)
    # the shell is eps thick on every side: take that off the extents, so a flat patch has a zero thickness extent
    return {**out, "area_mm2": float(s.volume / eps), "centroid_mm": [float(c.X), float(c.Y), float(c.Z)],
            "extent_mm": [max(0.0, float(v) - eps) for v in (bb.size.X, bb.size.Y, bb.size.Z)]}


def build(d: PrototypeDesign) -> Parts:
    b3d = _b3d()
    c, h = d.connection, d.hardware
    rj, delta = c.hinge_radius_mm, c.axial_offset_mm
    (p0, p1), (q0, q1) = d.lug_bands_mm
    px, py = c.pin_x_mm, rj
    R_rel = d.relief_radius_mm
    r_first = d.planform.stations[0][0]
    c_first = d.planform.stations[0][1]
    hub_r = d.hub_radius_mm

    def root_chord(r):                                       # placeholder root taper (outside the analysis span)
        if r >= r_first:
            return None
        return c_first * (0.55 + 0.45 * (r - (hub_r - 1.5)) / (r_first - (hub_r - 1.5)))

    prox = _loft(d, _radii(d, hub_r - 1.5, rj), 0.0, chord_of=root_chord)
    dist = _loft(d, _radii(d, rj + c.face_gap_mm, d.planform.tip_radius_mm), delta)
    big = 4.0 * max(s[1] for s in d.planform.stations) + 50.0

    # lugs (bosses) fused to their bodies
    prox = prox + _boss(b3d, px, py, p0, p1, c.boss_radius_mm)
    dist = dist + _boss(b3d, px, py, q0, q1, c.boss_radius_mm)
    # swept reliefs: nothing of the proximal above its band, nothing of the distal below its band, near the pin
    prox = prox - _zcyl(b3d, px, py, p1, p1 + big, R_rel)
    dist = dist - _zcyl(b3d, px, py, q0 - big, q0, R_rel)
    # spot faces for washer + head (below the proximal lug) and washer + clip (above the distal lug)
    spot = max(h.washer_od_mm, h.clip_od_mm, h.head_diameter_mm) / 2.0 + SPOT_CLEAR_MM
    prox = prox - _zcyl(b3d, px, py, p0 - big, p0, spot)
    dist = dist - _zcyl(b3d, px, py, q1, q1 + big, spot)
    # open stop: proximal pad and distal nose ahead of the pin (outside the relief radius)
    x_le = section_points(d, rj)[:, 0].min()
    x_front, x_back = x_le - c.nose_extension_mm, px - R_rel
    if not x_back - x_front > 1.0:
        raise RuntimeError("No room for the stop ahead of the pin (move the pin aft or extend the nose).")
    pad = (x_front, x_back, rj - c.pad_depth_mm, rj, p0, p1)
    # the nose rises into the distal root section (its mid-thickness over the nose width) so it fuses with it
    sec = section_points(d, rj + c.face_gap_mm + c.nose_depth_mm / 2.0, delta)
    inside = sec[(sec[:, 0] >= x_front) & (sec[:, 0] <= x_back)]
    if len(inside) < 2:
        raise RuntimeError("The stop nose lies ahead of the distal section (reduce the nose extension).")
    nose_top = max(q0 + 1.0, float(inside[:, 2].mean()))
    nose = (x_front, x_back, rj, rj + c.nose_depth_mm, p0, nose_top)
    if c.stop_tie:
        # a tie from each block into its own boss across the relief gap, inside its own lug band (the other segment
        # has nothing there: swept reliefs) and below the distal spot face
        x_tie = px - STOP_TIE_REACH * c.boss_radius_mm
        prox = prox + _box(b3d, x_back, x_tie, rj - c.pad_depth_mm, rj, p0, p1)
        dist = dist + _box(b3d, x_back, x_tie, rj + c.face_gap_mm, rj + c.nose_depth_mm, q0, min(nose_top, q1))
    stop_root = {"pad": _root_section(b3d, prox, pad), "nose": _root_section(b3d, dist, nose)}
    prox = _single(prox + _box(b3d, *pad), "proximal with stop pad")
    dist = _single(dist + _box(b3d, *nose), "distal with stop nose")
    # pin hole through both lugs
    r_hole = d.hole_diameter_mm / 2.0
    prox = prox - _hole(b3d, px, py, p0, p1, r_hole)
    dist = dist - _hole(b3d, px, py, q0, q1, r_hole)
    # hub sector (placeholder interface): cylinder with bore, fused to the proximal root
    hub = _zcyl(b3d, 0.0, 0.0, -d.hub_height_mm / 2.0, d.hub_height_mm / 2.0, hub_r)
    hub = hub - _zcyl(b3d, 0.0, 0.0, -d.hub_height_mm, d.hub_height_mm, d.hub_bore_mm / 2.0)
    prox_blade = _single(prox, "proximal")
    prox = _single(prox + hub, "proximal+hub")
    dist = _single(dist, "distal")

    # hardware on the pin axis: head + shank with groove, washers, clip (E-clip modelled as a full ring)
    zw0 = p0 - h.washer_thickness_mm
    zh0 = zw0 - h.head_height_mm
    zt = q1 + h.washer_thickness_mm
    z_end = zt + h.groove_width_mm + h.pin_end_mm
    pin = _zcyl(b3d, px, py, zh0, zw0, h.head_diameter_mm / 2.0) + _zcyl(b3d, px, py, zw0, z_end, c.pin_diameter_mm / 2.0)
    groove = (_zcyl(b3d, px, py, zt, zt + h.groove_width_mm, c.pin_diameter_mm / 2.0 + 0.1)
              - _zcyl(b3d, px, py, zt - 0.1, zt + h.groove_width_mm + 0.1, h.groove_diameter_mm / 2.0))
    pin = _single(pin - groove, "pin")
    ring = lambda z0, z1, ro, ri: _single(_zcyl(b3d, px, py, z0, z1, ro) - _zcyl(b3d, px, py, z0 - 1, z1 + 1, ri), "ring")  # noqa: E731
    hardware = {
        "pin": pin,
        "washer_head": ring(zw0, p0, h.washer_od_mm / 2, h.washer_id_mm / 2),
        "washer_clip": ring(q1, zt, h.washer_od_mm / 2, h.washer_id_mm / 2),
        "clip": ring(zt, zt + h.clip_thickness_mm, h.clip_od_mm / 2, h.groove_diameter_mm / 2),
    }
    meta = dict(x_le_hinge_mm=float(x_le), stop_x_mm=(float(x_front), float(x_back)),
                stop_z_mm=(float(p0), float(p1)), nose_z_mm=(float(p0), float(nose_top)),
                pin_z_mm=(float(zh0), float(z_end)), pin_length_mm=float(z_end - zw0), stop_root=stop_root,
                spot_radius_mm=float(spot), proximal_blade=prox_blade)
    return Parts(d, prox, dist, hardware, (px, py), meta)


def rotor(parts: Parts):
    """Hub with all proximal segments (one print) for the complete-rotor candidate."""
    b3d = _b3d()
    n = parts.design.planform.blade_count
    out = parts.proximal
    for k in range(1, n):
        out = out + parts.proximal.rotate(b3d.Axis.Z, 360.0 * k / n)
    return _single(out, "rotor")


def fit_test(parts: Parts):
    """Short proximal/distal sections around the joint for fit and motion tests (same joint, flat cut ends)."""
    b3d = _b3d()
    d = parts.design
    rj, L = d.connection.hinge_radius_mm, d.fit_section_mm
    big = 400.0
    keep_p = _box(b3d, -big, big, rj - L, rj + 30.0, -big, big)
    keep_d = _box(b3d, -big, big, rj - 30.0, rj + L, -big, big)
    return (_single(parts.meta["proximal_blade"] & keep_p, "fit proximal"),
            _single(parts.distal & keep_d, "fit distal"))


def fit_fixture(parts: Parts, clamp_mm=(20.0, 8.0), tab_mm=(12.0, 14.0, 3.0), lever_mm=30.0):
    """The fit pair as a measurement fixture: the proximal stub gets a flat clamp block on its inboard cut end (vise
    jaws on its z faces keep the rotor plane level) and the distal stub a flat load tab on its outboard cut end with
    a Ø3.2 hole on the span line through the pin at ``lever_mm`` from the pin (force or weight → torque about the pin;
    up/down load → tilt). Returns (proximal, distal, lever_mm).

    Print-ready: the proximal stub is trimmed at its lug's washer-seat plane z = p0 and the clamp block starts there,
    so that face prints on the bed; the distal is trimmed at its lug's washer-seat plane z = q1 with the tab top on
    it, so it prints inverted on that face and its running face is a free top surface. Neither cut touches the
    joint (pin, bosses, reliefs, stop nose and pad); only stub material away from the joint is removed."""
    b3d = _b3d()
    d = parts.design
    c = d.connection
    rj, L, px = c.hinge_radius_mm, d.fit_section_mm, c.pin_x_mm
    (p0, _), (_, q1) = d.lug_bands_mm
    big = 400.0
    y_in = rj - L
    sec = section_points(d, y_in)
    # the block touches the stub cut face (an overlap merges the bed faces into a pinched, non-manifold mesh face)
    block = _box(b3d, sec[:, 0].min(), sec[:, 0].max(), y_in - clamp_mm[0], y_in, p0, p0 + clamp_mm[1])
    fp, fd = print_trimmed_stubs(parts)
    prox = _single(fp + block, "fit proximal with clamp block")
    y_out = rj + L
    w, length, t = tab_mm
    if not (lever_mm - L >= 3.0 and L + length - lever_mm >= 3.0):           # hole on the tab, ≥ 3 mm from its ends
        raise RuntimeError("Load-tab hole does not fit on the tab (adjust the lever or the tab length).")
    out = section_points(d, y_out, c.axial_offset_mm)
    zt = q1                                                                      # tab top on the washer-seat plane
    if not float(out[np.abs(out[:, 0] - px) <= 2.0, 2].max()) > zt - t:
        raise RuntimeError("Load tab does not reach the distal stub section (raise the tab thickness).")
    tab = _box(b3d, px - w / 2.0, px + w / 2.0, y_out - 1.0, y_out + length, zt - t, zt)
    tab = tab - _zcyl(b3d, px, rj + lever_mm, zt - t - 1.0, zt + 1.0, 1.6)
    dist = _single(fd + tab, "fit distal with load tab")
    return prox, dist, float(lever_mm)


def print_trimmed_stubs(parts: Parts):
    """The fit-test stubs trimmed for printing (proximal: z ≥ p0, its washer-seat plane on the bed; distal: z ≤ q1,
    printed inverted on that plane), refused when a trim would remove joint material or clip the stop nose."""
    b3d = _b3d()
    d = parts.design
    c = d.connection
    rj, px = c.hinge_radius_mm, c.pin_x_mm
    fp, fd = fit_test(parts)
    (p0, _), (_, q1) = d.lug_bands_mm
    big = 400.0
    if parts.meta["nose_z_mm"][1] > q1 + 1e-6:
        raise RuntimeError("The stop nose rises above the distal washer-seat plane; the print trim would clip it.")
    x_front = parts.meta["stop_x_mm"][0]
    zone = (_zcyl(b3d, px, rj, -big, big, d.relief_radius_mm)               # the joint: relief radius and stop
            + _box(b3d, x_front, px, rj - c.pad_depth_mm, rj + c.nose_depth_mm, -big, big))
    for name, shape, cut in (("proximal", fp, _box(b3d, -big, big, -big, big, -big, p0)),
                             ("distal", fd, _box(b3d, -big, big, -big, big, q1, big))):
        removed = shape & cut                                        # None when nothing lies beyond the cut
        cut_joint = None if removed is None else removed & zone
        if cut_joint is not None and cut_joint.volume > 1e-2:                       # above boolean slivers at the cut plane
            raise RuntimeError(f"The {name} print trim would remove joint material (pin, boss, relief or stop).")
    return (_single(fp & _box(b3d, -big, big, -big, big, p0, big), "trimmed fit proximal"),
            _single(fd & _box(b3d, -big, big, -big, big, -big, q1), "trimmed fit distal"))


def hole_coupon(d: PrototypeDesign, steps=(0.0, 0.1, 0.2, 0.3, 0.4)):
    """Plate of the proximal lug thickness, printed in the same orientation, with holes Ø(pin + step) and k notches
    beside hole k (k = 1..n) to identify it: pick the step that gives the intended running fit with the real pin."""
    b3d = _b3d()
    t, pitch = d.lug_thicknesses_mm[0], 10.0
    w = pitch * len(steps) + 4.0
    plate = _box(b3d, 0.0, w, 0.0, 16.0, 0.0, t)
    for k, s in enumerate(steps):
        x = 7.0 + pitch * k
        plate = plate - _zcyl(b3d, x, 9.0, -1.0, t + 1.0, (d.connection.pin_diameter_mm + s) / 2.0)
        for j in range(k + 1):
            plate = plate - _box(b3d, x - 3.0 + 1.4 * j, x - 2.4 + 1.4 * j, -0.1, 1.2, -1.0, t + 1.0)
    return _single(plate, "hole coupon")


def untriangulated_faces(shape) -> list:
    """Indices of the faces of ``shape`` that carry no triangulation after meshing: the faces a mesh of it would leave out."""
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    return [i for i, face in enumerate(shape.faces()) if BRep_Tool.Triangulation_s(face.wrapped, TopLoc_Location()) is None]


def tessellate(shape, tol=0.05, angular_tol=0.2):
    """(vertices, triangles). When the mesher leaves a face without a triangulation (seams a few hundredths of a millimetre
    long on a flat face defeat it), the body is meshed again with the faces that lie on one surface merged: nothing is moved or
    rebuilt (``ShapeUpgrade_UnifySameDomain``, splines not concatenated). The mesher may say so with an error or leave the face
    out silently (a mesh with open edges of a body that has no hole); both are caught. The same body is first meshed again
    finer (no geometry change); then with same-surface faces merged; last with adjoining spline faces also joined (CadQuery's
    ``clean()``), each merge refused if it changes the volume by more than its bound. A face still left out is raised
    (``RuntimeError``: callers fail closed). Every attempt first drops the triangulation stored on the shape (in place), so a
    call always meshes at the tolerance it asks for, never at a finer one cached by an earlier call."""
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepTools import BRepTools
    from OCP.GProp import GProp_GProps
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

    def once(body, t, a):
        BRepTools.Clean_s(body.wrapped)                           # drop a cached mesh, so every face is meshed again
        try:
            v, f = body.tessellate(t, a)
        except AttributeError as exc:
            if "NbNodes" not in str(exc):                         # only the mesher's "face without a triangulation"
                raise
            return None
        return None if untriangulated_faces(body) else (np.array([[p.X, p.Y, p.Z] for p in v]), np.array(f, dtype=int))

    def volume(body):
        p = GProp_GProps()
        BRepGProp.VolumeProperties_s(body, p, 1e-6)
        return p.Mass()
    steps = ((1.0, 1.0), (0.5, 1.0), (0.25, 0.5))
    for k, a in steps:
        got = once(shape, k * tol, a * angular_tol)
        if got is not None:
            return got
    v0 = volume(shape.wrapped)
    for concat, bound in ((False, 1e-5), (True, 1e-4)):
        merged = ShapeUpgrade_UnifySameDomain(shape.wrapped, True, True, concat)
        merged.Build()
        if abs(volume(merged.Shape()) - v0) > bound * abs(v0):
            continue                                              # this merge would change the body: not used
        body = _b3d().Compound(merged.Shape())
        for k, a in steps:
            got = once(body, k * tol, a * angular_tol)
            if got is not None:
                return got
    raise RuntimeError("tessellate: a face is left without triangles at every tolerance tried, also with same-surface faces merged; not meshed.")


def weld(v, f, weld_mm=1e-5):
    """(vertices, triangles, collapsed): coincident vertices (within ``weld_mm``) merged and the triangles that collapse to a
    line or a point removed (their count returned). Nothing else is changed: no hole is filled and no edge is moved."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    v, f = np.asarray(v, dtype=float), np.asarray(f, dtype=int)
    pairs = cKDTree(v).query_pairs(weld_mm, output_type="ndarray")
    n = len(v)
    graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)) if len(pairs) else coo_matrix((n, n))
    _, label = connected_components(graph, directed=False)
    first = np.full(label.max() + 1, -1)
    for i in range(n - 1, -1, -1):                                # each merged vertex keeps its lowest index's position
        first[label[i]] = i
    used, idx = np.unique(label, return_inverse=True)
    vw, fw = v[first[used]], idx[f]
    area = 0.5 * np.linalg.norm(np.cross(vw[fw[:, 1]] - vw[fw[:, 0]], vw[fw[:, 2]] - vw[fw[:, 0]]), axis=1)
    bad = (fw[:, 0] == fw[:, 1]) | (fw[:, 1] == fw[:, 2]) | (fw[:, 0] == fw[:, 2]) | (area <= 1e-12)
    return vw, fw[~bad], int(bad.sum())


def mesh_report(v, f, weld_mm=1e-5) -> dict:
    """Counts that say whether a triangle mesh is a closed, consistently oriented surface: open (boundary) and non-manifold
    edges, triangles collapsed to a line, edges walked twice in the same direction (a flipped triangle), separate bodies, and
    the enclosed volume. Counted after welding coincident vertices; ``closed`` needs no open, non-manifold or flipped edge."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    vw, fw, collapsed = weld(v, f, weld_mm)
    directed = np.vstack([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]])
    undirected, count = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    _, dcount = np.unique(directed, axis=0, return_counts=True)
    used = np.unique(fw)
    remap = np.zeros(len(vw), dtype=int)
    remap[used] = np.arange(len(used))
    e = remap[undirected]
    graph = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(used), len(used)))
    components = connected_components(graph, directed=False)[0] if len(used) else 0
    volume = float(np.einsum("ij,ij->i", vw[fw[:, 0]], np.cross(vw[fw[:, 1]], vw[fw[:, 2]])).sum() / 6.0) if len(fw) else 0.0
    out = {"vertices": int(len(used)), "triangles": int(len(fw)), "degenerate_triangles": collapsed,
           "boundary_edges": int((count == 1).sum()), "nonmanifold_edges": int((count > 2).sum()),
           "orientation_conflicts": int((dcount > 1).sum()), "components": int(components), "volume_mm3": abs(volume),
           "outward": volume > 0.0, "weld_mm": weld_mm}
    out["closed"] = out["boundary_edges"] == 0 and out["nonmanifold_edges"] == 0 and out["orientation_conflicts"] == 0
    return out


def write_closed_stl(shape, path, tol=0.01, angular_tol=0.1, weld_mm=1e-5) -> dict:
    """A full printed part as a binary STL in millimetres, only when its mesh is closed: meshed with ``tessellate`` (which
    re-meshes a face the mesher left out), coincident vertices welded, collapsed triangles removed, oriented outward, and
    counted with ``mesh_report``. An open or non-manifold mesh is refused and nothing is written: a designed bore or a motion
    gap is never filled to make a mesh close. Returns the report with the volume ratio to the solid."""
    import struct
    from pathlib import Path
    path = Path(path)
    v, f = tessellate(shape, tol, angular_tol)
    vw, fw, collapsed = weld(v, f, weld_mm)
    report = mesh_report(vw, fw, weld_mm)
    report["degenerate_triangles"] = collapsed
    if not report["closed"] or report["triangles"] == 0:
        raise RuntimeError(f"write_closed_stl: mesh not closed ({report['boundary_edges']} open, {report['nonmanifold_edges']} non-manifold, "
                           f"{report['orientation_conflicts']} flipped edges); nothing written to {path.name}.")
    if not report["outward"]:
        fw = fw[:, ::-1]
        report["outward"] = True
    solid = float(shape.volume)
    report["volume_ratio_to_solid"] = report["volume_mm3"] / solid if solid else None
    p0, p1, p2 = vw[fw[:, 0]], vw[fw[:, 1]], vw[fw[:, 2]]
    nrm = np.cross(p1 - p0, p2 - p0)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-30)
    rec = np.zeros(len(fw), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, np.stack([p0, p1, p2], axis=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"PyFoldable closed mesh, millimetres".ljust(80, b" "))
        fh.write(struct.pack("<I", len(fw)))
        fh.write(rec.tobytes())
    report["units"] = "mm"
    return report


def read_stl(path):
    """(vertices, triangles) of a binary STL, one vertex per triangle corner (``mesh_report`` welds them)."""
    data = open(path, "rb").read()
    n = int(np.frombuffer(data, dtype="<u4", count=1, offset=80)[0])
    rec = np.frombuffer(data, dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")], count=n, offset=84)
    return rec["v"].reshape(-1, 3).astype(float), np.arange(3 * n).reshape(-1, 3)
