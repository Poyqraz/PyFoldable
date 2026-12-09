"""How well the joint's three layers (cheek, clearance, tongue, clearance, cheek) fit the thickened section, and what a
change of the slot itself would move. Analytic: the generator's own sections read in the hinge frame, no solids, no flow.

    ./venv/bin/python reports/prototype_13in_20261118/joint_revision_study_20261209/tools/slot_fit.py [KEY]

Every variant here is a surface of revolution about the pin (a flat, shifted, leaned, dished or tapered layer; another
lap radius) or a change of the section, so the tongue turns in its slot by construction: no variant is checked for the
fold here beyond that. Public record: ``slot_fit.json`` (shares of the lap circle's plan area on the blade and ratios to
the base design). Places, depths and sizes stay in ``outputs/private/joint_revision_study_20261209/``.

The recess model is the deployed nominal joint outboard of the split, where the tongue's layer is the blade cut to the
layer: a side is closed where its fixed cheek exists (at least ``FILL`` thick alone, or ``cheek_min`` with the other
one), otherwise the surface is the tongue's face (or the other cheek, or nothing) and the recess is the height from the
continuous skin down to it. Inboard of the split only the cheeks are counted: the tongue there is a tab, a tail and
fill lobes, which this model does not draw.
"""
import contextlib
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from pyfoldable.prototype import cad, clevis

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[1] / "outputs/private/joint_revision_study_20261209"
FILL = 0.8                                   # the candidate's cheek_fill_mm: a cheek alone is kept from this thickness
GRID = 0.25


@contextlib.contextmanager
def fade(share):
    """The generator fades the thickening to nothing over the last quarter of the chord (``scaled_profile``); the same
    profile with that share changed, for the duration of the block (analysis only: the generator has no such field)."""
    own = clevis.scaled_profile

    def scaled_profile(d, chord_mm, scale=1.0, radius_mm=None):
        prof = cad.printable_profile(d, chord_mm, radius_mm=radius_mm)
        n = (len(prof) + 1) // 2
        half = 0.5 * (prof[:n, 1] + prof[::-1][:n, 1])
        camber = np.concatenate([half, half[::-1][1:]])
        f = np.clip((1.0 - prof[:, 0]) / share, 0.0, 1.0)
        return np.column_stack([prof[:, 0], camber + (1.0 + (scale - 1.0) * f * f * (3.0 - 2.0 * f)) * (prof[:, 1] - camber)])
    clevis.scaled_profile = scaled_profile if share != 0.25 else own
    try:
        yield
    finally:
        clevis.scaled_profile = own


def frame_of(d, spec, offset=0.0, lean_deg=0.0):
    """The generator's hinge frame with the layer moved ``offset`` along the pin (negative: toward the pressure side) and
    leaned by ``lean_deg`` about the span axis (positive: the trailing side of the layer goes toward the pressure side)."""
    fr = dict(clevis.frame(d, spec))
    t = math.radians(lean_deg)
    e1, n = np.array(fr["e1"]), np.array(fr["n"])
    fr["e1"], fr["n"] = math.cos(t) * e1 - math.sin(t) * n, math.cos(t) * n + math.sin(t) * e1
    fr["P"] = np.array(fr["P"]) + offset * fr["n"]
    return fr


def skins(d, spec, fr, r_lap):
    """Upper and lower skin heights (w of the frame) of the thickened section on a plan grid inside the lap circle."""
    scale_of, pts = clevis.zone_scale(d, spec, fr)
    g = np.arange(-r_lap, r_lap + 1e-9, GRID)
    U, V = np.meshgrid(g, g, indexing="ij")
    up, lo = np.full(U.shape, np.nan), np.full(U.shape, np.nan)
    for j, v in enumerate(g):
        r = spec.hinge_radius_mm + float(v)
        sec = clevis.scaled_section(d, r, None, scale_of(r)) - fr["P"]
        u, w = sec @ fr["e1"], sec @ fr["n"]
        m = len(sec) // 2
        ok = (g > u.min() + 1e-6) & (g < u.max() - 1e-6)
        up[ok, j] = np.interp(g[ok], u[:m + 1][::-1], w[:m + 1][::-1])
        lo[ok, j] = np.interp(g[ok], u[m:], w[m:])
    return U, V, up, lo, dict(pts)[0.0]


def stack(up, lo, ws, ht, gap, cheek_min, lap=True, blade=True, fill=FILL, ht_slot=None):
    """The stack rule at points with skin heights ``up`` and ``lo``, the layer's middle at ``ws`` and half thickness ``ht``:
    (suction cheek, pressure cheek, tongue, through, suction recess, pressure recess). A cheek exists where it alone is at
    least ``FILL`` thick or both are at least ``cheek_min``; outside the lap circle (``lap`` false) the blade is whole. The
    recess of a side is the height from its skin to the first printed material: its cheek (none), else the tongue's face
    (none where the skin itself cuts the tongue), else the other cheek's slot face, else the whole thickness (through).
    ``ht_slot``: half height of the slot without its clearance where it does not follow the tongue (default: it does)."""
    hs = ht if ht_slot is None else ht_slot
    roof, floor = ws + hs + gap, ws - hs - gap
    with np.errstate(invalid="ignore"):
        cu, cl = up - roof, floor - lo
        both = (cu >= cheek_min) & (cl >= cheek_min)
        c_up, c_lo = (~lap & blade) | (lap & ((cu >= fill) | both)), (~lap & blade) | (lap & ((cl >= fill) | both))
        top, bot = np.minimum(up, ws + ht), np.maximum(lo, ws - ht)
        tongue = lap & (top > bot)
        through = lap & ~c_up & ~c_lo & ~tongue
        dep_s = np.where(c_up, 0.0, np.where(tongue, up - top, np.where(c_lo, np.maximum(0.0, up - floor), up - lo)))
        dep_p = np.where(c_lo, 0.0, np.where(tongue, bot - lo, np.where(c_up, np.maximum(0.0, roof - lo), up - lo)))
    return c_up, c_lo, tongue, through, dep_s, dep_p


def fit(d, spec, *, offset=0.0, lean_deg=0.0, slot_shift=0.0, dish=0.0, rim_tongue=None, sector=None, fade_share=0.25, window=None, fill=FILL):
    """One variant read on the base design's window (the lap circle of ``window`` on the blade, default the spec's own)."""
    r_win = spec.lap_radius_mm if window is None else window
    with fade(fade_share):
        fr = frame_of(d, spec, offset, lean_deg)
        U, V, up, lo, k_pin = skins(d, spec, fr, r_win)
    R = np.hypot(U, V)
    blade = np.isfinite(up) & (R <= r_win)
    lap = blade & (R <= spec.lap_radius_mm)                      # beyond a smaller lap radius the blade is whole
    ht, ht_slot = np.full(U.shape, 0.5 * spec.tongue_mm), None
    if rim_tongue is not None:                                   # a tongue that thins linearly from the tab's radius to the lap radius
        thin = 0.5 * (spec.tongue_mm + (rim_tongue - spec.tongue_mm) * np.clip((R - spec.tab_radius_mm) / (spec.lap_radius_mm - spec.tab_radius_mm), 0.0, 1.0))
        if sector is None:
            ht = thin
        else:
            # only where the fold allows it without thinning the tail or the fold-side neck: the slot's faces follow the tongue in the
            # fixed sector (polar angles from the trailing side toward the tip), and the tongue is thin wherever it passes that sector
            A = np.degrees(np.arctan2(V, U))
            ht_slot = np.where((A >= sector[0]) & (A <= sector[1]), thin, ht)
            ht = np.where((A >= sector[0] - spec.fold_stop_deg - 8.0) & (A <= sector[1]), thin, ht)
    ws = slot_shift - dish * R                                   # the layer's middle: shifted in the same knuckle, or a shallow cone
    c_up, c_lo, tongue, through, dep_s, dep_p = stack(up, lo, ws, ht, spec.axial_gap_mm, spec.cheek_min_mm, lap, blade, fill, ht_slot)
    with np.errstate(invalid="ignore"):
        fits3 = blade & ((up - lo) >= 2.0 * (ht + spec.axial_gap_mm + fill))
    zones = {"window": blade, "outboard": blade & (V > 0), "aft_outboard": blade & (V > 0) & (U > 0), "fore_outboard": blade & (V > 0) & (U <= 0),
             "aft_inboard": blade & (V <= 0) & (U > 0), "fore_inboard": blade & (V <= 0) & (U <= 0)}
    out = {"scale_at_pin": float(k_pin), "area": {k: float(z.sum()) * GRID ** 2 for k, z in zones.items()}}
    for k, z in zones.items():
        a = float(z.sum())
        out[k] = {"suction_cheek": float((c_up & z).sum()) / a, "pressure_cheek": float((c_lo & z).sum()) / a, "both_cheeks": float((c_up & c_lo & z).sum()) / a,
                  "three_layers_could_fit": float((fits3 & z).sum()) / a, "through": float((through & z).sum()) / a,
                  "recess_suction_mm3": float(np.nansum(np.where(z, dep_s, 0.0))) * GRID ** 2, "recess_pressure_mm3": float(np.nansum(np.where(z, dep_p, 0.0))) * GRID ** 2}
    return out


def variants(spec):
    """(key, what, spec, keyword arguments of ``fit``, what it costs in first-party terms)."""
    tt, ch, T = spec.tongue_mm, spec.cheek_mm, spec.thickness_mm
    thin = lambda t, c: replace(spec, tongue_mm=t, cheek_mm=c)                      # noqa: E731
    return [
        ("base", "the candidate as issued", spec, {}, {}),
        ("whatif_fill04", "calibration: cheeks kept from 0.4 mm instead of 0.8 (the earlier record's flow what-if: not distinguishable from the base in lift or drag)",
         spec, {"fill": 0.4}, {"flow": "solved in joint_continuity_20261208 without hardware: not distinguishable"}),
        ("shift04", "the slot 0.4 mm toward the pressure side in the same knuckle (cheeks 2.2 and 1.4)", spec, {"slot_shift": -0.4},
         {"cheek_bearing_ratio": {"suction": (ch + 0.4) / ch, "pressure": (ch - 0.4) / ch}}),
        ("offset04", "the whole stack 0.4 mm toward the pressure side, the section thickened to hold it (equal cheeks)", spec, {"offset": -0.4}, {}),
        ("lean2", "the layer leaned 2 deg about the span axis, trailing side toward the pressure side", spec, {"lean_deg": 2.0}, {"lean_deg": 2.0}),
        ("lean4", "the same, 4 deg", spec, {"lean_deg": 4.0}, {"lean_deg": 4.0}),
        ("lean_minus2", "leaned 2 deg the other way (trailing side toward the suction side)", spec, {"lean_deg": -2.0}, {"lean_deg": -2.0}),
        ("lean_minus3", "the same, 3 deg", spec, {"lean_deg": -3.0}, {"lean_deg": -3.0}),
        ("lean_minus4", "the same, 4 deg", spec, {"lean_deg": -4.0}, {"lean_deg": -4.0}),
        ("dish", "the layer a shallow cone about the pin, 1.5 deg toward the pressure side", spec, {"dish": math.tan(math.radians(1.5))}, {}),
        ("gap020", "axial clearance 0.20 mm instead of 0.25 each side (cheeks 1.85)", replace(spec, axial_gap_mm=0.20, cheek_mm=ch + 0.05), {}, {"axial_gap_mm": 0.20}),
        ("tongue16", "tongue 1.6 mm, cheeks 2.0 (the same knuckle)", thin(1.6, 2.0), {}, {"tongue_area_ratio": 1.6 / tt, "tongue_bending_ratio": (1.6 / tt) ** 2, "cheek_bearing_ratio": 2.0 / ch}),
        ("rim12", "tongue 2.0 mm inside the tab's radius thinning to 1.2 mm at the lap radius all round, slot faces conical", spec, {"rim_tongue": 1.2},
         {"tongue_area_ratio_at_the_rim": 1.2 / tt, "tongue_bending_ratio_at_the_rim": (1.2 / tt) ** 2}),
        ("sector12", "the same taper only in the trailing outboard sector (slot faces follow from 35 to 85 deg; the tail and the fold-side neck keep 2.0 mm)", spec,
         {"rim_tongue": 1.2, "sector": (35.0, 85.0)}, {"tongue_area_ratio_at_the_rim_in_the_sector": 1.2 / tt}),
        ("lap85", "lap radius 85 % of the issued one", replace(spec, lap_radius_mm=0.85 * spec.lap_radius_mm), {"window": spec.lap_radius_mm}, {"lap_radius_ratio": 0.85}),
        ("fade15", "the thickening held to 85 % of the chord (fade over the last 15 % instead of 25 %)", spec, {"fade_share": 0.15}, {"fade_share": 0.15}),
        ("rim_cheek12", "rim_cheek_mm 1.2 instead of 0.8 (an existing field: the section thicker toward the outboard rim)", replace(spec, rim_cheek_mm=1.2), {}, {}),
    ], T


def main(key="S95R"):
    sys.path.insert(0, str(HERE.parent / "joint_continuity_20261208" / "tools"))
    import jc                                                    # the designs of the record before this one (needs the private source blade)
    c = jc.context(key)
    d, spec = c["d"], c["spec"]
    rows, _ = variants(spec)
    res = {k: fit(d, s, **kw) for k, _, s, kw, _ in rows}
    base = res["base"]
    unit = base["outboard"]["recess_suction_mm3"] + base["outboard"]["recess_pressure_mm3"]
    rec = lambda r, sd: r["outboard"][f"recess_{sd}_mm3"] / unit                    # noqa: E731
    # the best a rigid placement of the flat layer can do in this model: lean, shift and cone searched together
    search = [(lean, shift, cone, fit(d, spec, lean_deg=lean, slot_shift=shift, dish=math.tan(math.radians(cone))))
              for lean in (-4.0, -3.0, -2.0, 0.0, 2.0, 4.0) for shift in (-0.4, -0.2, 0.0, 0.2, 0.4) for cone in (-1.0, 0.0, 1.0)]
    placed = {"searched": "lean -4 to 4 deg, shift -0.4 to 0.4 mm, cone -1 to 1 deg (90 placements of the issued stack in the issued section)",
              "least_suction_recess": min(rec(r, "suction") for *_, r in search), "least_pressure_recess": min(rec(r, "pressure") for *_, r in search),
              "base_suction_recess": rec(base, "suction"), "base_pressure_recess": rec(base, "pressure")}
    best = min(search, key=lambda q: rec(q[3], "suction"))
    placed["at_least_suction_recess"] = {"lean_deg": best[0], "slot_shift_mm": best[1], "cone_deg": best[2], "pressure_recess": rec(best[3], "pressure")}
    fr = clevis.frame(d, spec)
    law = lambda k: clevis.travel_law(clevis.fold_edge_distance(fr, spec), k * spec.lap_radius_mm + spec.radial_gap_mm)      # noqa: E731
    PRIVATE.mkdir(parents=True, exist_ok=True)
    (PRIVATE / f"slot_fit_{key}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    pub = {"kind": "pyfoldable.prototype.slot_fit_study/1", "physical_qualification": False, "design": key, "date": "2026-12-09",
           "method": "the generator's thickened sections read in the hinge frame on a 0.25 mm plan grid inside the lap circle; analytic stack rule, no solids, "
                     "no flow, no fold check (every variant is a surface of revolution about the pin or a change of the section)",
           "cheek_kept_from_mm": FILL, "zones": "quadrants about the pin: aft is the trailing side, outboard the tip side",
           "shares_are_of": "each zone's own plan area on the base design's lap circle", "recesses_are_in_units_of": "the base design's whole recess volume outboard of the split, both sides together",
           "limits": ["a geometric proxy: no flow case backs any variant", "inboard of the split only the fixed cheeks are counted",
                      "the band's pointwise rule stands in for the generator's three-station polygon"], "variants": []}
    pub["suction_step_at_a_cheeks_edge_mm"] = spec.cheek_min_mm + spec.axial_gap_mm
    pub["placement_search"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in placed.items()}
    pub["free_fold_by_the_travel_law_deg"] = {"issued_lap_radius": round(law(1.0), 1), "lap_radius_85_percent": round(law(0.85), 1), "lap_radius_70_percent": round(law(0.70), 1),
                                              "what": "the fold two full-thickness blades allow outside the wall circle, before any bite; the folded stop's bite is bounded to a corner"}
    for k, what, _, _, cost in rows:
        r = res[k]
        row = {"key": k, "what": what, "section_thickness_at_the_pin_ratio": r["scale_at_pin"] / base["scale_at_pin"], **cost}
        for z in ("window", "aft_outboard", "aft_inboard", "fore_outboard", "fore_inboard"):
            row[z] = {q: round(r[z][q], 3) for q in ("suction_cheek", "pressure_cheek", "both_cheeks", "three_layers_could_fit", "through")}
        for z in ("outboard", "aft_outboard", "fore_outboard"):
            row[z if z != "outboard" else "outboard_half"] = {**row.get(z, {}), **{f"recess_{sd}": round(r[z][f"recess_{sd}_mm3"] / unit, 3) for sd in ("suction", "pressure")}}
        pub["variants"].append(row)
    (HERE / "slot_fit.json").write_text(json.dumps(pub, indent=1) + "\n", encoding="utf-8")
    print(f"{'key':14s} k_pin  | aft-outboard: s_cheek p_cheek both fit3 | rec_s rec_p (outboard half, base total = 1) | aft-out rec_s rec_p | fore-out rec_s rec_p | window both")
    for k, *_ in rows:
        r, p = res[k], next(x for x in pub["variants"] if x["key"] == k)
        ao = r["aft_outboard"]
        print(f"{k:14s} {r['scale_at_pin'] / base['scale_at_pin']:.3f} | {ao['suction_cheek']:.3f} {ao['pressure_cheek']:.3f} {ao['both_cheeks']:.3f} {ao['three_layers_could_fit']:.3f} | "
              f"{p['outboard_half']['recess_suction']:.2f} {p['outboard_half']['recess_pressure']:.2f} | {p['aft_outboard']['recess_suction']:.2f} "
              f"{p['aft_outboard']['recess_pressure']:.2f} | {p['fore_outboard']['recess_suction']:.2f} {p['fore_outboard']['recess_pressure']:.2f} | {r['window']['both_cheeks']:.3f}")
    return pub


if __name__ == "__main__":
    main(*sys.argv[1:])
