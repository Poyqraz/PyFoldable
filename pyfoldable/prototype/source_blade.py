"""A blade reconstructed from a caller-supplied APC PE0 station table and two section coordinate sets.

What the file gives, and how it is read here (``reconstruction_check`` measures each reading against the file's own
check columns):

- stations: radius, chord between the mould's leading- and trailing-edge parting lines, twist of that line, the
  thickness ratio, and the leading-edge parting line's fore-aft (SWEEP) and vertical (RAKE) position;
- two section names with a transition start and end radius, and the rule "airfoils are scaled based on thickness
  ratio". Read as: inboard of the start the first section, outboard of the end the second, between them a blend that
  is linear in radius (the file does not state the blend law: an assumption); at every station the thickness
  distribution is scaled **about the camber line** to the table's ratio, the camber line itself is not scaled.

What it is not: the manufacturer's CAD. The coordinates of the two sections are the caller's (a public coordinate
file, or an equivalent the file itself names); the vendor's own section coordinates, blend law and trailing-edge
thickness are not in the file. The result is an equivalent section reconstruction on the vendor's planform.

Frame: the project's blade frame (x chordwise, + toward the trailing edge; y span; z thrust). The file's fore-aft
axis is + toward the leading edge, so x = −SWEEP. Lengths are scaled by one factor to the requested diameter
(geometric similarity); twist and the normalised sections are not changed by it.

The station table and anything that reproduces it are the vendor's: a design built here carries them and belongs in
a private folder, never in a public commit. Numerical reconstruction; physical qualification is false.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from pyfoldable.core.models import AirfoilDefinition

from . import cad, clevis
from .design import Planform, PrototypeDesign

N_SIDE = 48                         # chord stations per side, as ``cad.printable_profile``
TIP_FINISH_STEP_MM = 1.0            # stations of a tip finish are no further apart than this (``PrintRule.min_chord_mm``)
OUTER_FRACTION = 0.98               # the blade's stations end here, as the project template's do (the source tip runs
#                                     out to a point: not printable, and outside the rotor route's span)
BLEND_LAW = "linear in radius between the file's transition start and end (assumed: the file names no law)"
THICKNESS_RULE = "thickness distribution scaled about the camber line to the table's ratio; camber line unchanged"


@dataclass(frozen=True)
class PrintRule:
    """What printing changes on a section. The sizes are absolute (a nozzle does not scale with the blade), so a
    small blade is changed more than a large one, and each size has its own sections."""
    te_mm: float = 0.8                  # printable trailing edge: two extrusion widths of a 0.4 mm nozzle
    te_fraction: float = 0.4            # ... but never more than this fraction of the section's largest thickness
    min_thickness_mm: float = 1.2       # thinner sections are thickened about the camber line (three extrusion widths)
    te_blend_start: float = 0.5         # x/c where the trailing-edge thickening starts (as ``PrintModel.te_blend_start``)
    min_chord_mm: float = 0.0           # tip finish (0: none): the table's tip runs out to a point; outboard of OUTER_FRACTION the
    #                                     stations are set on a fine grid and the chord is lifted, by a quadratic in the chord, to
    #                                     this length at the tip radius, at the table's trailing edge. Stations more than half
    #                                     a grid step inboard of OUTER_FRACTION are the table's own and do not change

    @property
    def tag(self) -> str:
        return (f"print(te{self.te_mm:g},cap{self.te_fraction:g},tmin{self.min_thickness_mm:g}"
                + (f",cmin{self.min_chord_mm:g}" if self.min_chord_mm > 0.0 else "") + ")")

    def thickness_ratio(self, table_ratio: float, chord_mm: float) -> float:
        return max(table_ratio, self.min_thickness_mm / chord_mm)

    def te_over_chord(self, thickness_ratio: float, chord_mm: float) -> float:
        return min(self.te_mm, self.te_fraction * thickness_ratio * chord_mm) / chord_mm


def smooth_profile(coordinates, n_side: int = N_SIDE) -> np.ndarray:
    """Selig-order section on the shared cosine chord stations, from a cubic spline through the given points along
    the contour (chord-length parameter), split at the table's own leading-edge point: that point and the two
    trailing-edge points are kept exactly, so the chord line stays the table's datum. A published coordinate table
    has some thirty points per side; straight lines between them leave a faceted leading edge, on which the panel
    solver loses angles it solves on the smooth section (the first polar attempt of the real-profile study completed
    half of its cells for that reason)."""
    from scipy.interpolate import CubicSpline
    raw = np.asarray(coordinates, dtype=float)
    raw = raw[np.concatenate([[True], np.linalg.norm(np.diff(raw, axis=0), axis=1) > 1e-12])]
    le = int(np.argmin(raw[:, 0]))
    if not 0 < le < len(raw) - 1:
        raise ValueError("Section coordinates must be in Selig order (upper trailing edge, leading edge, lower trailing edge).")
    t = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(raw, axis=0), axis=1))])
    spline = CubicSpline(t, raw)
    x0, x1 = raw[le, 0], max(raw[0, 0], raw[-1, 0])
    xs = x0 + (x1 - x0) * 0.5 * (1.0 - np.cos(math.pi * np.arange(n_side) / (n_side - 1)))

    def side(t_end):
        pts = spline(np.linspace(t[le], t_end, 4001))             # from the leading edge to this side's trailing-edge point
        rising = np.concatenate([[True], pts[1:, 0] > np.maximum.accumulate(pts[:, 0])[:-1]])   # a spline nose may bulge past the table's
        z = np.interp(xs, pts[rising, 0], pts[rising, 1])
        z[0], z[-1] = raw[le, 1], pts[-1, 1]
        return z
    zu, zl = side(0.0), side(t[-1])
    x, c = (xs - x0) / (x1 - x0), x1 - x0
    return np.vstack([np.column_stack([x, zu / c])[::-1], np.column_stack([x, zl / c])[1:]])


def thickness_form(coordinates, n_side: int = N_SIDE) -> tuple:
    """(x, camber, thickness) of a section on the shared chord stations, trailing edge → leading edge. A section
    already on those stations is read as it is; any other coordinate set goes through ``smooth_profile``."""
    p = np.asarray(coordinates, dtype=float)
    stations = 0.5 * (1.0 - np.cos(math.pi * np.arange(n_side) / (n_side - 1)))
    on_stations = (len(p) == 2 * n_side - 1 and np.allclose(p[:n_side, 0], stations[::-1], atol=1e-9)
                   and np.allclose(p[n_side - 1:, 0], stations, atol=1e-9))
    if not on_stations:
        p = smooth_profile(p, n_side)
    up, lo = p[:n_side], p[::-1][:n_side]
    return up[:, 0], 0.5 * (up[:, 1] + lo[:, 1]), up[:, 1] - lo[:, 1]


def section_profile(first, second, blend: float, thickness_ratio: float, n_side: int = N_SIDE) -> np.ndarray:
    """Normalised Selig-order section: camber line and unit thickness shape of the two sections blended by ``blend``
    (0: first, 1: second), then the thickness scaled so its maximum is ``thickness_ratio``."""
    if not 0.0 <= blend <= 1.0 or not thickness_ratio > 0.0:
        raise ValueError("blend must lie in [0, 1] and the thickness ratio must be positive.")
    x, c1, t1 = thickness_form(first.coordinates, n_side)
    _, c2, t2 = thickness_form(second.coordinates, n_side)
    camber = (1.0 - blend) * c1 + blend * c2
    shape = (1.0 - blend) * t1 / t1.max() + blend * t2 / t2.max()
    half = 0.5 * thickness_ratio * shape / shape.max()
    upper = np.column_stack([x, camber + half])                    # trailing edge → leading edge
    lower = np.column_stack([x, camber - half])[::-1]              # leading edge → trailing edge
    return np.vstack([upper, lower[1:]])


def blend_at(geo, station_m: float) -> float:
    """0 inboard of the file's first transition radius, 1 outboard of its last, linear between."""
    t = sorted(tr.station_m for tr in geo.airfoil_transitions)
    if len(t) != 2:
        raise ValueError("The reconstruction reads a file with two section declarations (transition start and end).")
    return float(np.clip((station_m - t[0]) / (t[1] - t[0]), 0.0, 1.0)) if t[1] > t[0] else float(station_m >= t[1])


def source_tip_m(geo) -> float:
    """The radial reference: the last station of the table (its tip), not the rounded RADIUS line or a nominal size."""
    return geo.stations[-1].station_m


def _span_stations(geo, outer_fraction: float) -> list:
    """The table's stations from the hub transition to ``outer_fraction`` of the tip, the outer end interpolated."""
    tip, end = source_tip_m(geo), outer_fraction * source_tip_m(geo)
    rows = [s for s in geo.stations if geo.hub_transition_m - 1e-12 <= s.station_m <= end + 1e-12]
    if len(rows) < 2:
        raise ValueError("Fewer than two stations between the hub transition and the outer end.")
    if end - rows[-1].station_m > 1e-9 * tip:
        a, b = rows[-1], next(s for s in geo.stations if s.station_m > end)
        w = (end - a.station_m) / (b.station_m - a.station_m)
        mix = lambda k: getattr(a, k) + w * (getattr(b, k) - getattr(a, k))            # noqa: E731
        rows.append(type(a)(end, mix("chord_m"), mix("thickness_ratio"), mix("twist_rad"), mix("sweep_m"), mix("rake_m")))
    return rows


def _fine_tip_rows(rows: list, r_from: float, step_m: float) -> list:
    """The rows with the span outboard of ``r_from`` on an even grid no coarser than ``step_m``, every column by shape-preserving
    cubic interpolation of the table (its last row kept as it is). A tip's last sections differ so much from one another that a
    loft through them alone rings; uneven spacing (a table row close to ``r_from``) makes a loft ring as well, so the table's
    rows inside the zone are not stations of their own."""
    from scipy.interpolate import PchipInterpolator
    names = ("chord_m", "thickness_ratio", "twist_rad", "sweep_m", "rake_m")
    x = np.array([s.station_m for s in rows])
    law = {n: PchipInterpolator(x, [getattr(s, n) for s in rows]) for n in names}
    r_end = rows[-1].station_m
    grid = np.linspace(r_from, r_end, int(math.ceil((r_end - r_from) / step_m - 1e-9)) + 1)[:-1]
    keep = [s for s in rows if s.station_m < r_from - 0.5 * (grid[1] - grid[0] if len(grid) > 1 else step_m)]
    return keep + [type(rows[0])(float(r), *(float(law[n](r)) for n in names)) for r in grid] + [rows[-1]]


def printed_profile(prof: np.ndarray, te_over_chord: float, blend_start: float) -> np.ndarray:
    """A section with its trailing edge opened to ``te_over_chord`` by a smooth ramp from ``blend_start``, symmetric
    about the camber line (the rule of ``cad.printable_profile``)."""
    n = (len(prof) + 1) // 2
    out = prof.copy()
    add = max(0.0, te_over_chord - (prof[0, 1] - prof[-1, 1])) / 2.0
    ramp = np.clip((prof[:, 0] - blend_start) / (1.0 - blend_start), 0.0, 1.0) ** 2
    out[:n, 1] += add * ramp[:n]
    out[n - 1:, 1] -= add * ramp[n - 1:]
    return out


def planform(geo, first: AirfoilDefinition, second: AirfoilDefinition, *, diameter_mm: float | None = None,
             outer_fraction: float = OUTER_FRACTION, printable: PrintRule | None = None) -> Planform:
    """The source blade as a planform with spanwise sections, scaled to ``diameter_mm`` (default: its own size).
    ``printable``: the print changes are made on the sections here (thickness floor, trailing edge), at this size."""
    tip = source_tip_m(geo)
    k = 1000.0 if diameter_mm is None else 0.5 * diameter_mm / tip
    rows = _span_stations(geo, outer_fraction)
    floor = 0.0 if printable is None else printable.min_chord_mm
    r_from, r_end = OUTER_FRACTION * tip, rows[-1].station_m
    lift = max(0.0, floor - rows[-1].chord_m * k)                  # what the last station's own chord lacks of the floor
    if any(s.chord_m * k < floor for s in rows if s.station_m <= r_from + 1e-12):
        raise ValueError(f"min_chord_mm {floor:g}: a station inboard of {OUTER_FRACTION:g} R has a shorter chord; the floor is a tip finish only.")
    if lift > 0.0 and r_end > r_from + 1e-12:
        rows = _fine_tip_rows(rows, r_from, TIP_FINISH_STEP_MM / k)

    c_end = rows[-1].chord_m * k
    c_from = next((s.chord_m * k for s in rows if abs(s.station_m - r_from) < 1e-12), c_end)
    if lift > 0.0 and 2.0 * lift >= c_from - c_end:
        raise ValueError(f"min_chord_mm {floor:g}: more than half of the taper outboard of {OUTER_FRACTION:g} R; the finish would bulge.")

    def chord_of(s):
        """The table's chord, outboard of OUTER_FRACTION lifted by a quadratic in the chord: the table's slope where the finish
        begins (no kink), the floor at the tip, and falling all the way when the table's chord falls."""
        c = s.chord_m * k
        if lift <= 0.0 or s.station_m <= r_from + 1e-12:
            return c
        u = min(1.0, max(0.0, (c_from - c) / (c_from - c_end)))
        return max(floor, c + lift * u * u)                       # never under the floor, whatever the table does on the way
    more = lambda s: chord_of(s) - s.chord_m * k                   # noqa: E731  what the floor adds, toward the leading edge
    stations = tuple((round(s.station_m * k, 6), round(chord_of(s), 6), round(math.degrees(s.twist_rad), 6)) for s in rows)

    def profile(s):
        chord = chord_of(s)
        ratio = s.thickness_ratio if printable is None else printable.thickness_ratio(s.thickness_ratio, chord)
        prof = section_profile(first, second, blend_at(geo, s.station_m), ratio)
        if printable is not None:
            prof = printed_profile(prof, printable.te_over_chord(ratio, chord), printable.te_blend_start)
        return tuple((round(float(x), 9), round(float(z), 9)) for x, z in prof)
    # the leading-edge datum; a lengthened chord keeps the table's trailing edge, so its leading edge moves along the chord line
    sections = tuple((round(s.station_m * k, 6), round(-s.sweep_m * k - more(s) * math.cos(s.twist_rad), 6),
                      round(s.rake_m * k + more(s) * math.sin(s.twist_rad), 6), profile(s)) for s in rows)
    profile_id = f"pe0-{geo.source_sha256[:12]}:{first.id}>{second.id}" + ("" if printable is None else f":{printable.tag}")
    return Planform(profile_id, 2.0 * tip * k, stations, f"apc_pe0:{geo.title.split()[0]}", 1.0, 1.0, geo.blade_count,
                    sections=sections)


def design(geo, first: AirfoilDefinition, second: AirfoilDefinition, *, diameter_mm: float | None = None,
           name: str | None = None, printable: PrintRule | None = None, outer_fraction: float = OUTER_FRACTION,
           **changes) -> PrototypeDesign:
    """The planform as a design with the project's placeholder hub (``changes``: dotted fields as
    ``design.with_changes``). The print model's own trailing-edge rule is switched off: a source blade's print
    changes are in its sections (``printable``), or it has none."""
    from .design import with_changes
    plan = planform(geo, first, second, diameter_mm=diameter_mm, outer_fraction=outer_fraction, printable=printable)
    d = PrototypeDesign(plan, name=name or f"{plan.template_id.split(':')[1]}-D{plan.diameter_mm:.0f}")
    return with_changes(d, **{"print_model.min_te_thickness_mm": 0.0, **changes})


def reconstruction_check(geo, first: AirfoilDefinition, second: AirfoilDefinition, outer_fraction: float = OUTER_FRACTION) -> dict:
    """The reconstructed sections (no print change) against the file's own check columns, station by station:
    largest thickness, section area and the top surface's highest point. Lengths in mm at the source's own size.
    ``camber_scaled`` repeats the highest-point check for the other reading of the scaling rule (every ordinate
    scaled, the camber with it), so the reading used here is a measured choice and not a preference."""
    rows = []
    x, c1, t1 = thickness_form(first.coordinates)
    _, c2, t2 = thickness_form(second.coordinates)
    for s in _span_stations(geo, outer_fraction):
        if not s.max_thickness_m > 0.0:                      # the interpolated end station carries no check columns
            continue
        b = blend_at(geo, s.station_m)
        prof = section_profile(first, second, b, s.thickness_ratio)
        up = prof[:N_SIDE]
        th = up[:, 1] - prof[::-1][:N_SIDE, 1]
        c, tw = s.chord_m * 1000.0, s.twist_rad
        top = lambda z: float((s.rake_m * 1000.0 + (-x * math.sin(tw) + z * math.cos(tw)) * c).max())   # noqa: E731
        k1, k2 = s.thickness_ratio / t1.max(), s.thickness_ratio / t2.max()
        scaled_top = (1.0 - b) * (c1 + 0.5 * t1) * k1 + b * (c2 + 0.5 * t2) * k2
        area = abs(float(np.trapezoid(th, x) if hasattr(np, "trapezoid") else np.trapz(th, x))) * c * c
        # centroid of the stacked section in the file's axes (fore-aft + toward the leading edge, elevation): the file's
        # mass offsets CGY, CGZ are the only columns that tell which way SWEEP is measured
        px, zs = prof[:, 0] * c, prof[:, 1] * c
        cr = px * np.roll(zs, -1) - np.roll(px, -1) * zs
        a2 = 0.5 * cr.sum()
        cx, cz = float(((px + np.roll(px, -1)) * cr).sum() / (6.0 * a2)), float(((zs + np.roll(zs, -1)) * cr).sum() / (6.0 * a2))
        fore = s.sweep_m * 1000.0 - (cx * math.cos(tw) + cz * math.sin(tw))
        elev = s.rake_m * 1000.0 + (-cx * math.sin(tw) + cz * math.cos(tw))
        rows.append({"r_over_R": s.station_m / source_tip_m(geo), "blend": b,
                     "cg_fore_aft_error_mm": fore - s.cg_y_m * 1000.0, "cg_fore_aft_error_if_sweep_reversed_mm": -fore - s.cg_y_m * 1000.0,
                     "cg_elevation_error_mm": elev - s.cg_z_m * 1000.0,
                     "max_thickness_error_mm": float(th.max()) * c - s.max_thickness_m * 1000.0,
                     "area_ratio": area / (s.cross_section_m2 * 1e6) if s.cross_section_m2 > 0 else None,
                     "zhigh_error_mm": top(up[:, 1]) - s.zhigh_m * 1000.0,
                     "zhigh_error_camber_scaled_mm": top(scaled_top) - s.zhigh_m * 1000.0})

    def band(key, sel):
        v = [r[key] for r in rows if sel(r) and r[key] is not None]
        return None if not v else {"mean": float(np.mean(v)), "min": float(min(v)), "max": float(max(v)), "stations": len(v)}
    zones = {"first_section": lambda r: r["blend"] == 0.0, "blend": lambda r: 0.0 < r["blend"] < 1.0,
             "second_section": lambda r: r["blend"] == 1.0}
    return {"stations": len(rows), "thickness_rule": THICKNESS_RULE, "blend_law": BLEND_LAW,
            "zones": {z: {k: band(k, sel) for k in ("max_thickness_error_mm", "area_ratio", "zhigh_error_mm", "zhigh_error_camber_scaled_mm",
                                                    "cg_fore_aft_error_mm", "cg_fore_aft_error_if_sweep_reversed_mm", "cg_elevation_error_mm")}
                      for z, sel in zones.items()},
            "rows": rows}


# --------------------------------------------------------------------------------------------- sections for polars
def section_airfoil(d: PrototypeDesign, radius_mm: float, scale: float = 1.0) -> AirfoilDefinition:
    """The printable section of a blade at one radius, with the joint zone's thickness ``scale`` when given: the
    coordinates the solids are lofted through there (``clevis.scaled_profile``). Works for any planform."""
    chord, _ = d.section(radius_mm)
    prof = clevis.scaled_profile(d, chord, scale, radius_mm)
    R = d.planform.tip_radius_mm
    return AirfoilDefinition(f"{d.section_identity}@{radius_mm / R:.4f}R*t{scale:.4f}",
                             f"clevis.scaled_profile at r/R {radius_mm / R:.6f}, chord/R {chord / R:.6f}, scale {scale:.6f}",
                             tuple((float(x), float(z)) for x, z in prof), {"r_over_R": radius_mm / R, "thickness_scale": scale})


def thickness_ratio(d: PrototypeDesign, radius_mm: float, scale: float = 1.0) -> float:
    prof = np.array(section_airfoil(d, radius_mm, scale).coordinates)
    n = (len(prof) + 1) // 2
    return float((prof[:n, 1] - prof[::-1][:n, 1]).max())


def zone_anchors(d: PrototypeDesign, spec: clevis.ClevisSpec) -> list:
    """[(radius_mm, scale)] at the control points of a blended joint's thickened zone (``clevis.zone_scale``): the
    two zone ends at scale 1 and every station between them at its own scale."""
    if spec.skin != "blended":
        return []
    _, pts = clevis.zone_scale(d, spec)
    return [(spec.hinge_radius_mm + v, float(s)) for v, s in pts]


SAME_SECTION_TOL = 1e-7             # normalised coordinates: a scaled blade's stations are rounded to 1e-6 mm, so its
#                                     sections repeat the reference's to about 1e-9; 1e-7 of a chord is nanometres


def families_from_store(store: dict) -> list:
    """[(coordinates, PolarFamily)] of a section polar store (``tools/section_polars.py``): every family with at
    least one complete table, with the coordinates it was computed for. A table that does not carry its family's
    coordinate hash is refused."""
    from pyfoldable.core.models import PolarTable
    from pyfoldable.core.polar import PolarFamily
    out = []
    for key, f in store["families"].items():
        if not f["tables"]:
            continue
        if any(t["metadata"].get("airfoil_coordinate_sha256") != key for t in f["tables"]):
            raise ValueError(f"Polar family {key[:12]} holds a table of another section.")
        tables = tuple(PolarTable(**{**t, **{q: tuple(t[q]) for q in ("alpha_rad", "cl", "cd", "cm")}}) for t in f["tables"])
        out.append((np.asarray(f["coordinates"], dtype=float), PolarFamily(tables)))
    return out


def family_for(d: PrototypeDesign, radius_mm: float, scale: float, families: list):
    """The stored family computed for the coordinates the blade has at this radius (to ``SAME_SECTION_TOL``, so that
    geometrically similar blades share families). A missing one is an error, never a neighbour's polar."""
    mine = np.asarray(section_airfoil(d, radius_mm, scale).coordinates, dtype=float)
    for coords, family in families:
        if coords.shape == mine.shape and float(np.abs(coords - mine).max()) <= SAME_SECTION_TOL:
            return family
    R = d.planform.tip_radius_mm
    raise KeyError(f"No polar family for the section at r/R {radius_mm / R:.4f} (thickness scale {scale:.4f}).")


def schedule(d: PrototypeDesign, anchors, families: list, name: str):
    """Spanwise polar schedule from [(radius_mm, scale)] anchors and ``families_from_store``: each anchor gets the
    family of the very section the blade has there; coefficients are blended linearly in radius between anchors."""
    from pyfoldable.core.polar_spanwise import SpanwisePolarAnchor, SpanwisePolarSchedule
    R = d.planform.tip_radius_mm
    return SpanwisePolarSchedule(name, tuple(SpanwisePolarAnchor(r / R, family_for(d, r, s, families)) for r, s in sorted(anchors)))
