"""Shared inputs of the real-profile study: where the private source lives and how it is loaded.

The owner's PE0 file and everything that reproduces its station table (designs, section coordinates, polar tables,
solids) stay under ``outputs/private/`` (git-ignored). Only provenance, bands and results go to this report folder.
"""
import hashlib
import json
from pathlib import Path

from pyfoldable.core.airfoil import airfoil_coordinate_sha256, parse_airfoil_coordinates
from pyfoldable.core.apc_pe0 import parse_apc_pe0
from pyfoldable.core.profile_catalog import load_project_airfoil
from pyfoldable.prototype import clevis, rotor_family as rf, source_blade as sb
from pyfoldable.prototype.design import from_json, to_json

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parents[1]
P13 = ROOT / "reports/prototype_13in_20261118"
PRIVATE = ROOT / "outputs/private/source"
PE0 = ROOT / "outputs/private/pe0/13x55MR-PERF.PE0"
E63 = ROOT / "outputs/private/airfoils/e63.dat"
E63_URL = "https://m-selig.ae.illinois.edu/ads/coord/e63.dat"
E63_SHA256 = "eb90138d5e0b2476c99e431651475e3a6b058872b368e0793e3b5e0383988f9d"     # the UIUC file as fetched 2026-12-02
SECOND = "NACA4412"                 # the file's own note: "APC12 airfoil is equivalent to NACA 4412"
POLARS = PRIVATE / "polars.json"


def source():
    """(geometry, first section, second section) from the private files; the E63 bytes must be the pinned ones."""
    geo = parse_apc_pe0(PE0.read_bytes(), source_url="owner upload (local file, not redistributed)")
    raw = E63.read_bytes()
    if hashlib.sha256(raw).hexdigest() != E63_SHA256:
        raise SystemExit(f"{E63} is not the pinned UIUC file")
    names = [t.airfoil_id for t in sorted(geo.airfoil_transitions, key=lambda t: t.station_m)]
    if names != ["E63", "APC12"] or not any("APC12" in n and "NACA 4412" in n for n in geo.notes):
        raise SystemExit(f"the file declares {names} / {geo.notes}: this study reads E63 and an APC12 = NACA 4412 note")
    return geo, parse_airfoil_coordinates(raw.decode("ascii"), airfoil_id="E63", source=E63_URL), load_project_airfoil(SECOND)


RULE = sb.PrintRule()               # the print changes of every printable blade here (absolute sizes)
# span anchors of the polar schedules (r/R) besides the blade's two ends and the file's two transition radii: close
# enough that a linear blend of coefficients follows the linear blend of the sections
ANCHORS = (0.20, 0.25, 0.30, 0.40, 0.50, 0.65, 0.75, 0.85)
# rotor sizes with their own polar set (printable sections differ with size): every A, B and C size of the search
# grid, and two D sizes (h/R 0.80 and 0.70 from the shaft). Other D sizes have no polar set: "not covered".
POLAR_FRACTIONS = {"A": rf.HINGE_FRACTIONS, "B": rf.HINGE_FRACTIONS, "C": rf.HINGE_FRACTIONS, "D": (0.80, 0.70)}


def parent(dims: rf.RotorDimensions, printable: bool = True, src=None):
    """The source blade at a candidate's diameter: printable (``RULE``) or as the source (no print change). It
    depends on the tip radius only (the placeholder hub follows it)."""
    geo, first, second = src or source()
    return sb.design(geo, first, second, diameter_mm=dims.diameter_mm, printable=RULE if printable else None,
                     name=f"src-R{dims.tip_radius_mm:.1f}-{'print' if printable else 'asis'}",
                     **{"hub_radius_mm": dims.hub_radius_mm, "hub_height_mm": 12.0 * dims.scale})


# The rotor model's span starts here. Inboard of it the source blade's sections are twisted 25 to 35 deg and work
# at angles (stalled at low advance ratio, negative when the rotor is lightly loaded) that the attached-flow polars
# do not hold, and bounds are errors, not clamps. The inner span is therefore left out of the strip model: it gives
# no thrust and no torque there (a declared root cutout, stated with every aerodynamic number).
AERO_ROOT = 0.30


def anchor_fractions(geo) -> list:
    tip = sb.source_tip_m(geo)
    t0, t1 = sorted(t.station_m for t in geo.airfoil_transitions)
    return sorted({geo.hub_transition_m / tip, sb.OUTER_FRACTION, t0 / tip, t1 / tip, *ANCHORS})


def aero_view(d):
    """The blade as the rotor model sees it: the same sections and stacking, stations from ``AERO_ROOT`` outward."""
    from dataclasses import replace
    r0 = AERO_ROOT * d.planform.tip_radius_mm
    chord, twist = d.section(r0)
    stations = ((round(r0, 6), round(chord, 6), round(twist, 6)),) + tuple(s for s in d.planform.stations if s[0] > r0 + 1e-6)
    return replace(d, planform=replace(d.planform, stations=stations))


def baseline_anchors(d, geo, aero: bool = False) -> list:
    """[(radius_mm, 1.0)] of a nonfolding blade's polar schedule; the two ends are the blade's own end stations.
    ``aero``: only the anchors of the rotor model's span (from ``AERO_ROOT``)."""
    R = d.planform.tip_radius_mm
    xs = anchor_fractions(geo)
    radii = [d.planform.stations[0][0], *(x * R for x in xs[1:-1]), d.planform.stations[-1][0]]
    return [(r, 1.0) for r in radii if not aero or r >= AERO_ROOT * R - 1e-6]


def polar_sizes() -> list:
    """Distinct rotor sizes (as dimensions) that get a polar set, smallest first."""
    out = {}
    for fam, fractions in POLAR_FRACTIONS.items():
        for g in rf.search_grid(fam, "shaft" if fam == "D" else None):
            if any(abs(g.hinge_radius_mm / g.tip_radius_mm - x) < 1e-9 for x in fractions):
                out.setdefault(round(g.tip_radius_mm, 3), g)
    return [out[k] for k in sorted(out)]


def ct4_spec() -> clevis.ClevisSpec:
    return clevis.ClevisSpec(**json.loads((P13 / "CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])


def save_private(name: str, d) -> Path:
    path = PRIVATE / "designs" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_json(d), encoding="utf-8")
    return path


def load_private(name: str):
    return from_json((PRIVATE / "designs" / f"{name}.json").read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


__all__ = ["ROOT", "HERE", "P13", "PRIVATE", "POLARS", "source", "parent", "ct4_spec", "save_private", "load_private", "sha",
           "airfoil_coordinate_sha256", "sb", "rf", "clevis"]
