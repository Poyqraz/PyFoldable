"""Full-rotor candidates of the folding propeller: an explicit dimensional contract, four dimensional families, the
parent blade of a candidate and a screening that needs no solids.

Symmetric two-bladed rotor, lengths in mm from the shaft axis unless a field says otherwise:

- ``R`` tip radius (deployed swept diameter D = 2R), ``h`` hinge radius, ``b`` hub outer radius;
- fixed radial span outside the hub ``h − b``; outer (folding) radial span ``R − h``.

A part's bounding-box length, the material overlap at the hinge and a radial span are three different quantities;
only the radial spans are defined here.

Families (13 in = 330.2 mm appears in each, in a different place):

- **A** 13-inch complete rotor: D = 330.2, R = 165.1; free: h.
- **B** 13 inches from the shaft to the tip: R = 330.2, D = 660.4; free: h.
- **C** 13-inch fixed inner rotor plus tips: h = 165.1; free: outer length, R = h + L.
- **D** 13-inch fixed portion on one side plus a tip: h = 330.2 measured from the shaft, or h = b + 330.2 measured
  from the hub edge. The origin of that length must be stated; nothing here chooses it.

The parent blade of a candidate is the project template scaled geometrically with R (chord, hub, printable trailing
edge): a deliberately similar radial distribution, declared as such. Similar sections have identical normalised
coordinates, so section polars of the 13-inch reference apply at the same r/R, at the candidate's own Reynolds and
Mach numbers. Mass, loads, hardware and measurements are never scaled from another candidate: they are recomputed.

Numerical screening; physical qualification is false.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace

from . import clevis
from .design import IN_TO_MM, MATERIALS, STEEL, PrototypeDesign, planform_from_template, with_changes

THIRTEEN_IN_MM = 13.0 * IN_TO_MM                # 330.2
FAMILIES = ("A", "B", "C", "D")
ORIGINS = ("shaft", "hub_edge")
REFERENCE_RADIUS_MM = THIRTEEN_IN_MM / 2.0      # the template's 13-inch realisation: scale 1
REFERENCE_HUB_MM, REFERENCE_TE_MM = 15.0, 0.8   # placeholder hub and printable trailing edge at scale 1
# Search ranges, stated before any outcome. h/R ≥ 0.5: the outer blade is no longer than the hinge radius, so a folded
# tip does not pass the shaft line. h/R ≤ 0.8: further out the chord cannot hold the lap disc (each candidate is still
# checked by ``clevis.validate``). Families C and D reach those bounds through their outer length L = h (1/x − 1).
HINGE_FRACTIONS = (0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80)
HARDWARE = ("ct4", "interface", "scaled")
PIN_FRICTION = 0.3                              # exploratory: the seating lever is compared with μ·d/2
SAME_SECTION_TOL = 1e-12                        # normalised coordinates: scaling a chord and its trailing edge alike
#                                                 leaves the section unchanged up to floating-point round-off


class DimensionError(ValueError):
    """A family was given the wrong free dimension, or dimensions that do not make a rotor."""


@dataclass(frozen=True)
class RotorDimensions:
    family: str
    tip_radius_mm: float                        # R, from the shaft axis
    hinge_radius_mm: float                      # h, from the shaft axis
    hub_radius_mm: float                        # b
    length_origin: str                          # where the family's 13-inch length is measured from

    @property
    def diameter_mm(self):
        return 2.0 * self.tip_radius_mm

    @property
    def fixed_span_mm(self):
        return self.hinge_radius_mm - self.hub_radius_mm

    @property
    def outer_span_mm(self):
        return self.tip_radius_mm - self.hinge_radius_mm

    @property
    def scale(self):
        return self.tip_radius_mm / REFERENCE_RADIUS_MM


def dimensions(family: str, *, hub_radius_mm: float, hinge_radius_mm: float | None = None,
               outer_length_mm: float | None = None, length_origin: str | None = None) -> RotorDimensions:
    """Resolve a family's free dimension into (R, h, b). A and B take the hinge radius; C and D take the outer
    length. D also takes the origin of its 13-inch length; no default is applied to it."""
    if family not in FAMILIES:
        raise DimensionError(f"Aile {family!r} tanınmıyor: {', '.join(FAMILIES)}.")
    given = {"hinge_radius_mm": hinge_radius_mm, "outer_length_mm": outer_length_mm}
    free = "hinge_radius_mm" if family in "AB" else "outer_length_mm"
    other = "outer_length_mm" if family in "AB" else "hinge_radius_mm"
    if given[free] is None or given[other] is not None:
        raise DimensionError(f"{family} ailesinin serbest boyutu {free}; {other} verilmez.")
    for name, v in (("hub_radius_mm", hub_radius_mm), (free, given[free])):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise DimensionError(f"{name} pozitif ve sonlu bir uzunluk olmalı (mm).")
    if family == "D":
        if length_origin not in ORIGINS:
            raise DimensionError("D ailesinde 13 inçlik sabit bölümün nereden ölçüldüğü yazılmalı: "
                                 "length_origin = 'shaft' (milden) veya 'hub_edge' (göbek kenarından).")
    elif length_origin not in (None, "shaft"):
        raise DimensionError(f"{family} ailesinde uzunluklar milden ölçülür.")
    origin = length_origin or "shaft"
    if family == "A":
        R, h = REFERENCE_RADIUS_MM, float(hinge_radius_mm)
    elif family == "B":
        R, h = THIRTEEN_IN_MM, float(hinge_radius_mm)
    else:
        h = {"C": REFERENCE_RADIUS_MM, "D": THIRTEEN_IN_MM}[family] + (hub_radius_mm if origin == "hub_edge" else 0.0)
        R = h + float(outer_length_mm)
    if not hub_radius_mm < h < R:
        raise DimensionError(f"Göbek < mafsal < uç olmalı: b = {hub_radius_mm:g}, h = {h:g}, R = {R:g} mm.")
    return RotorDimensions(family, R, h, float(hub_radius_mm), origin)


def search_grid(family: str, length_origin: str | None = None) -> list[RotorDimensions]:
    """The candidates of a family over the stated hinge fractions (hub at the placeholder ratio of the template).
    C and D have a fixed h, so their hub radius follows from the tip radius each fraction gives."""
    out = []
    for x in HINGE_FRACTIONS:
        if family in "AB":
            R = REFERENCE_RADIUS_MM if family == "A" else THIRTEEN_IN_MM
            out.append(dimensions(family, hub_radius_mm=REFERENCE_HUB_MM * R / REFERENCE_RADIUS_MM, hinge_radius_mm=x * R,
                                  length_origin=length_origin))            # an origin given to A or B is refused, not ignored
            continue
        base = REFERENCE_RADIUS_MM if family == "C" else THIRTEEN_IN_MM
        if length_origin == "hub_edge":                        # h = b + base and b = k·15, R = h / x, k = R / 165.1
            R = base / (x - REFERENCE_HUB_MM / REFERENCE_RADIUS_MM)
        else:
            R = base / x
        b = REFERENCE_HUB_MM * R / REFERENCE_RADIUS_MM
        h = base + (b if length_origin == "hub_edge" else 0.0)
        out.append(dimensions(family, hub_radius_mm=b, outer_length_mm=R - h, length_origin=length_origin))
    return out


def parent_design(root, dims: RotorDimensions, name: str | None = None) -> PrototypeDesign:
    """The nonfolding parent blade of a candidate: the 13x5.5-class project template at the candidate's diameter,
    with the printable trailing edge scaled alike (geometric similarity) and the candidate's hub radius. The hub
    height and bore stay placeholders: no motor interface is declared."""
    k = dims.scale
    plan = planform_from_template(root, diameter_mm=dims.diameter_mm, **{key.split(".")[1]: v for key, v in clevis.REFERENCE_PARAMS.items()})
    d = PrototypeDesign(plan)
    return with_changes(d, **{"print_model.min_te_thickness_mm": REFERENCE_TE_MM * k, "hub_radius_mm": dims.hub_radius_mm,
                              "hub_height_mm": d.hub_height_mm * k,
                              "name": name or f"{dims.family}-D{dims.diameter_mm:.0f}-ref"})


_PLANAR = ("pin_x_mm", "lap_radius_mm", "root_length_mm", "tab_radius_mm", "tail_reach_mm", "zone_in_mm", "zone_out_mm")
_STACK = ("tongue_mm", "cheek_mm", "pin_diameter_mm", "rim_cheek_mm")


def joint_spec(base: clevis.ClevisSpec, dims: RotorDimensions, hardware: str) -> clevis.ClevisSpec:
    """The joint of a candidate from the issued one (``base``: CT4).

    - ``ct4``: every dimension as issued, only moved to the candidate's hinge radius.
    - ``interface``: the pin, hole, tongue, cheeks and gaps as issued (the measured interface), the in-plane
      dimensions (pin position, lap disc, root, tab, tail, blends) scaled with the blade.
    - ``scaled``: the stack scaled as well (a new pin). Gaps and clearances stay: they are process dimensions.

    Any of them is a new joint identity; none inherits the specimen's protocol or load steps."""
    if hardware not in HARDWARE:
        raise DimensionError(f"Donanım seçeneği {hardware!r} tanınmıyor: {', '.join(HARDWARE)}.")
    k = dims.scale
    keys = () if hardware == "ct4" else _PLANAR if hardware == "interface" else _PLANAR + _STACK
    changes = {key: getattr(base, key) * k for key in keys}
    # the name carries what varies inside the family: the hinge radius (A, B) or also the outer length (C, D: h is fixed)
    free = "" if dims.family in "AB" else f"-L{dims.outer_span_mm:.0f}"
    return replace(base, name=f"{dims.family}-h{dims.hinge_radius_mm:.0f}{free}-{hardware}", hinge_radius_mm=dims.hinge_radius_mm, **changes)


def candidate(root, base: clevis.ClevisSpec, family: str, hinge_fraction: float, hardware: str, length_origin: str | None = None) -> tuple:
    """(dimensions, parent blade, joint) of one candidate of the search grid."""
    dims = next((g for g in search_grid(family, length_origin) if abs(g.hinge_radius_mm / g.tip_radius_mm - hinge_fraction) < 1e-9), None)
    if dims is None:
        raise DimensionError(f"Mafsal oranı {hinge_fraction:g} tarama ızgarasında yok: {HINGE_FRACTIONS}.")
    return dims, parent_design(root, dims), joint_spec(base, dims, hardware)


def identity(d: PrototypeDesign, spec: clevis.ClevisSpec, dims: RotorDimensions) -> str:
    """One identity for a candidate: its dimensional family and origin, its parent blade and print model, and its
    joint. CAD, aerodynamic sections and FE geometry of a candidate all refer to it."""
    import hashlib
    import json
    key = {"kind": "pyfoldable.prototype.rotor_candidate/1", "dimensions": asdict(dims), "joint": clevis.identity(d, spec)}
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


LOAD_KEYS = ("cf_force_n", "seating_moment_nmm", "bearing_tongue_mpa", "bearing_cheeks_mpa", "pin_bending_mpa", "pin_shear_mpa",
             "printed_pin_bending_ratio", "steel_pin_bending_ratio")
NO_SPEED = "eşit itki devri bulunamadı: yük hesaplanmadı (polar kapsamı dışında)"


def screen(d: PrototypeDesign, spec: clevis.ClevisSpec, dims: RotorDimensions, rpm: float | None, bed_mm: float = 256.0) -> dict:
    """One candidate from sections and laws only (no solids, no polars): does it fold, does the centrifugal load seat
    it, how much the section must be thickened, the pin load and hand stresses at ``rpm``, and whether the two blade
    parts fit the printer. ``reasons`` lists why a candidate is excluded; an excluded candidate keeps its numbers.

    ``rpm = None``: the rotor has no speed (no equal-thrust point inside the polar data). Whether the blade seats and
    its seating lever M/P do not depend on the speed and are kept; every load and stress is left out (never a zero)
    and ``reasons_load`` says why."""
    if rpm is None:
        row = screen(d, spec, dims, 1000.0, bed_mm)
        return {**{k: v for k, v in row.items() if k not in LOAD_KEYS}, "rpm": None, "reasons_load": [NO_SPEED]}
    row = {"candidate": spec.name, "family": dims.family, "length_origin": dims.length_origin, "hardware": spec.name.rsplit("-", 1)[-1],
           "tip_radius_mm": dims.tip_radius_mm, "diameter_mm": dims.diameter_mm, "hinge_radius_mm": dims.hinge_radius_mm,
           "hub_radius_mm": dims.hub_radius_mm, "fixed_span_mm": dims.fixed_span_mm, "outer_span_mm": dims.outer_span_mm,
           "hinge_fraction": dims.hinge_radius_mm / dims.tip_radius_mm, "scale": dims.scale, "rpm": rpm,
           "identity": identity(d, spec, dims)}
    base = clevis.study_row(d, spec, target_deg=0.0, rpm=rpm)
    if "travel_deg" not in base:                               # not a valid joint in this blade
        return {**row, "reasons": [base["reason"]]}
    surf = clevis.surface_report(d, spec)
    P, M = base["cf_force_n"], base["seating_moment_nmm"]
    dia, t, c = spec.pin_diameter_mm, spec.tongue_mm, spec.cheek_mm
    arm = c / 2.0 + spec.axial_gap_mm + t / 4.0               # as clevis_kit.step_checks: half the pin load per cheek
    mat = MATERIALS[d.print_model.material]
    lever = M / P if P > 0 else float("nan")
    inner_len, outer_len = dims.hinge_radius_mm + spec.wall_radius_mm, dims.outer_span_mm + spec.lap_radius_mm + spec.tail_reach_mm
    hand = {"bearing_tongue_mpa": P / (dia * t), "bearing_cheeks_mpa": P / (2.0 * dia * c),
            "pin_bending_mpa": 32.0 * (P / 2.0) * arm / (math.pi * dia ** 3), "pin_shear_mpa": (P / 2.0) / (math.pi * dia * dia / 4.0)}
    reasons = [r for r in base["reason"].split(" · ") if r]
    if surf["max_thickness_ratio"] > 0.25:
        reasons.append(f"mafsal bölgesinde kalınlık oranı %{100 * surf['max_thickness_ratio']:.0f} (> %25)")
    if lever <= PIN_FRICTION * dia / 2.0:
        reasons.append(f"oturma kolu {lever:.2f} mm, pim sürtünme kolunun (μ·d/2 = {PIN_FRICTION * dia / 2.0:.2f} mm) altında")
    if max(inner_len - dims.hub_radius_mm, outer_len) > bed_mm * math.sqrt(2.0):
        reasons.append(f"kanat parçası tablanın köşegeninden ({bed_mm * math.sqrt(2.0):.0f} mm) uzun (yalnız uzunluk; genişlik payı katı modelde)")
    return {**row, "travel_deg": base["travel_deg"], "chord_at_hinge_mm": base["chord_mm"], "tilt_deg": base["tilt_deg"],
            "outer_mass_g": base["outer_mass_g"], "cf_force_n": P, "seating_moment_nmm": M, "seating_lever_mm": lever,
            "friction_lever_mm": PIN_FRICTION * dia / 2.0, "knuckle_thickness_mm": spec.thickness_mm,
            "blade_thickness_at_pin_mm": surf["reference_thickness_at_pin_mm"], "max_thickness_ratio": surf["max_thickness_ratio"],
            "smooth_deviation_mm": surf["smooth_deviation_mm"], "affected_span_fraction": surf["affected_span_mm"] / (dims.tip_radius_mm - dims.hub_radius_mm),
            "pin_diameter_mm": dia, **hand,
            "printed_pin_bending_ratio": hand["pin_bending_mpa"] / mat["tensile_z_mpa"], "steel_pin_bending_ratio": hand["pin_bending_mpa"] / STEEL["bending_mpa"],
            "inner_part_length_mm": inner_len - dims.hub_radius_mm, "outer_part_length_mm": outer_len,
            "folded": base["folded"], "reasons": reasons}


# ------------------------------------------------------------------------------------------------- aerodynamics
def outer_aero_resultant(d: PrototypeDesign, polars, row: dict, about_mm, r_from_mm: float) -> dict:
    """The complete aerodynamic load on one blade outboard of ``r_from_mm`` from a rotor point (``aero.run_point``
    row), as a force and a moment about the point ``about_mm`` (the pin point), in the blade frame [N, N·mm].

    Each annulus carries its thrust (+z) and its tangential force dQ/r (+x: against the rotation) at the section's
    own aerodynamic centre, taken as the quarter-chord point of the section as it is stacked (sweep and rake
    included), and its pitching moment c_m q c² about the span axis (+y nose-up) from the same polar the rotor point
    used. Nothing is lumped at a single radius, so the drag acts at its own radius and the torsion is kept.
    Not included: the radial (spanwise) force of a swept section and any three-dimensional effect at the joint."""
    import numpy as np

    from . import aero, cad
    P = np.asarray(about_mm, dtype=float)
    nb, R = d.planform.blade_count, d.planform.tip_radius_mm
    rho, mu = aero.ATMOSPHERE["air_density_kg_m3"], aero.ATMOSPHERE["dynamic_viscosity_pa_s"]
    F, M, M_pitch, n_el = np.zeros(3), np.zeros(3), 0.0, 0
    thrust_r = drag_r = 0.0
    for e in row["elements"]:
        if e["r_mm"] < r_from_mm:
            continue
        w = e["width_mm"] / 1000.0
        f = np.array([e["dQ_dr_nm_per_m"] / (e["r_mm"] / 1000.0) * w / nb, 0.0, e["dT_dr_n_per_m"] * w / nb])
        x, z = cad.quarter_chord(d, e["r_mm"])
        cm = polars.section(e["r_mm"] / R).query(alpha_rad=math.radians(e["alpha_deg"]), reynolds=e["reynolds"], mach=e["mach"]).cm
        pitch = cm * 0.5 * (e["reynolds"] * mu) ** 2 / rho * w * 1000.0       # c_m q c² Δr, with q c² = (Re μ)² / (2 ρ)  [N·mm]
        F += f
        M += np.cross(np.array([x, e["r_mm"], z]) - P, f) + np.array([0.0, pitch, 0.0])
        M_pitch += pitch
        thrust_r += e["r_mm"] * f[2]
        drag_r += e["r_mm"] * f[0]
        n_el += 1
    if not n_el:
        raise ValueError("No annulus of the rotor point lies outboard of the given radius.")
    return {"force_n": F.tolist(), "moment_about_point_nmm": M.tolist(), "thrust_n": float(F[2]), "drag_n": float(F[0]),
            "thrust_radius_mm": thrust_r / F[2] if F[2] else None, "drag_radius_mm": drag_r / F[0] if F[0] else None,
            "pitching_moment_nmm": M_pitch, "annuli": n_el, "from_radius_mm": r_from_mm,
            "application": "each annulus at the quarter-chord point of its stacked section; pitching moment about the span axis"}


def similar_polars(d: PrototypeDesign, reference: PrototypeDesign, record: dict):
    """Section polars of a geometrically similar candidate from the reference blade's stored record: each chord
    family is anchored at the same r/R, after the candidate's section at the scaled chord is shown to have the very
    coordinates the family was computed for. Reynolds and Mach are the candidate's own at every query."""
    import numpy as np

    from pyfoldable.core.polar_spanwise import SpanwisePolarAnchor, SpanwisePolarSchedule

    from . import aero
    k = d.planform.tip_radius_mm / reference.planform.tip_radius_mm
    anchors = []
    for chord, family in aero.families_from_record(reference, record).items():
        mine, theirs = (np.array(aero.section_airfoil(x, c).coordinates) for x, c in ((d, chord * k), (reference, chord)))
        if mine.shape != theirs.shape or np.abs(mine - theirs).max() > SAME_SECTION_TOL:   # the same shape to round-off
            raise ValueError(f"The candidate's section at {chord * k:.2f} mm is not the reference section at {chord:.2f} mm: "
                             "its polars do not apply.")
        x = aero.radius_at_chord(reference, chord) / reference.planform.tip_radius_mm      # similar blades: the same r/R
        if abs(d.section(x * d.planform.tip_radius_mm)[0] - chord * k) > 1e-4 * chord * k:
            raise ValueError("The candidate's planform is not the reference's scaled: its chord at the anchor differs.")
        anchors.append((x, family))
    anchors.sort(key=lambda a: a[0])
    return SpanwisePolarSchedule(f"{d.section_identity}:similar-to-{reference.name}", tuple(SpanwisePolarAnchor(x, f) for x, f in anchors))
