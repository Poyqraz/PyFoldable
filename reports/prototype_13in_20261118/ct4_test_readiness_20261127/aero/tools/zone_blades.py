"""The blades compared in the CT4 aero study: the reference blade, the blade with CT4's thickened joint zone, and
a few what-if options for a thinner zone. Geometry only; imported by ``rotor_polars.py`` and ``rotor_compare.py``.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/zone_blades.py

writes ``zone_variants.json``. Every blade has the reference chord, twist and camber line outside the zone. Inside
it the section is ``clevis.scaled_profile`` at the local chord with the thickness scale of ``clevis.zone_scale``:

- ``reference``: scale 1 (the unmodified section, at the same span stations).
- ``CT4``: ``clevis.zone_scale`` for ``study.spec_of("CT4")``, unchanged.
- ``A_plane_aligned``: CT4 with the drift term of ``zone_scale``'s ``need()`` removed at every station. No single
  flat hinge plane does this, so it is the upper bound of what re-aligning the plane could give, not a design.
- ``B_chord_110`` / ``B_chord_115``: CT4's knuckle in a zone whose chord is 10 % / 15 % larger (cosine ramps over the
  two blend lengths, grown about the quarter chord; pin point re-centred on the widened section). Not a designed
  planform: no fold-clearance, mass or CAD check was made for it.
- ``C_CT2-t60`` / ``C_CT2-t56``: ``clevis.zone_scale`` for the thinner-knuckle candidates of ``candidates.json``. They
  are CT2 derivatives (3-part stack split differently from CT4), kept as recorded there.

Polar anchors: the six control points of ``zone_scale``, the quarter points of the three long cosine blends and the
middle of the root-to-pin stretch. The polar schedule blends linearly in radius between anchors.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from pyfoldable.core.providers import AirfoilDefinition
from pyfoldable.prototype import clevis
from pyfoldable.prototype.design import with_changes

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
STORED = ROOT / "reports/prototype_13in_20261118/clevis_surface_strength_20261127"
sys.path.insert(0, str(STORED / "tools"))
import study  # noqa: E402

VARIANTS = {
    "reference": {"spec": "CT4", "reference": True},
    "CT4": {"spec": "CT4"},
    "A_plane_aligned": {"spec": "CT4", "drift": False},
    "B_chord_110": {"spec": "CT4", "chord_factor": 1.10},
    "B_chord_115": {"spec": "CT4", "chord_factor": 1.15},
    "C_CT2-t60": {"spec": "CT2-t60"},
    "C_CT2-t56": {"spec": "CT2-t56"},
}


def design():
    return clevis.reference_design(ROOT)


def cosine(pts, v: float) -> float:
    """The blend law of ``clevis.zone_scale``: cosine between control points, 1 outside."""
    if v <= pts[0][0] or v >= pts[-1][0]:
        return pts[0][1] if v <= pts[0][0] else pts[-1][1]
    for (v0, s0), (v1, s1) in zip(pts, pts[1:]):
        if v0 <= v <= v1:
            return s0 + (s1 - s0) * 0.5 * (1.0 - np.cos(np.pi * (v - v0) / (v1 - v0)))
    raise ValueError(v)


def control_v(spec) -> tuple:
    rw = spec.wall_radius_mm
    return (-(rw + 2.0 + spec.zone_in_mm), -(rw + 2.0), 0.0, 0.5 * spec.hole_diameter_mm + 3.0, rw, rw + spec.zone_out_mm)


def chord_points(spec, factor: float) -> list:
    v = control_v(spec)
    return [(v[0], 1.0), (v[1], factor), (v[4], factor), (v[5], 1.0)]


def zone_points(d, spec, drift: bool = True, chord_factor: float = 1.0):
    """``clevis.zone_scale``'s control points recomputed with two what-if switches, and the drift of the section's
    middle off the hinge plane at each station [mm]. With the defaults it reproduces ``zone_scale`` (checked)."""
    fr = clevis.frame(d, spec)
    rj = spec.hinge_radius_mm
    cp = chord_points(spec, chord_factor)

    def chord(v):
        return d.section(rj + v)[0] * cosine(cp, v)
    sec = clevis.scaled_section(d, rj, chord(0.0))
    m = len(sec) // 2
    zu = float(np.interp(spec.pin_x_mm, sec[:m + 1, 0][::-1], sec[:m + 1, 2][::-1]))
    zl = float(np.interp(spec.pin_x_mm, sec[m:, 0], sec[m:, 2]))
    P = np.array([spec.pin_x_mm, rj, 0.5 * (zu + zl)])

    def need(v, half):
        s = clevis.scaled_section(d, rj + v, chord(v)) - P
        u, w = s @ fr["e1"], s @ fr["n"]
        up, lo = float(np.interp(0.0, u[:m + 1][::-1], w[:m + 1][::-1])), float(np.interp(0.0, u[m:], w[m:]))
        mid = 0.5 * (up + lo)
        return max(1.0, (half + (abs(mid) if drift else 0.0)) / (0.5 * (up - lo))), mid
    v = control_v(spec)
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm
    full = [(x, *need(x, 0.5 * spec.thickness_mm)) for x in v[1:4]]
    rim, rim_mid = need(v[4], slot + spec.rim_cheek_mm)
    pts = [(v[0], 1.0), *((x, k) for x, k, _ in full), (v[4], min(full[-1][1], rim)), (v[5], 1.0)]
    return pts, {f"{x:g}": mid for x, mid in [*((x, mid) for x, _, mid in full), (v[4], rim_mid)]}


def anchor_v(spec) -> list:
    v = control_v(spec)
    quarter = [a + q * (b - a) for a, b in ((v[0], v[1]), (v[3], v[4]), (v[4], v[5])) for q in (0.25, 0.5, 0.75)]
    return sorted({*v, *quarter, 0.5 * (v[1] + v[2])})


def thickness_ratio(d, chord_mm: float, scale: float) -> float:
    prof = clevis.scaled_profile(d, chord_mm, scale)
    n = (len(prof) + 1) // 2
    return float((prof[:n, 1] - prof[::-1][:n, 1]).max())


def variant(d, name: str) -> dict:
    cfg = VARIANTS[name]
    spec = study.spec_of(cfg["spec"])
    rj = spec.hinge_radius_mm
    factor = cfg.get("chord_factor", 1.0)
    cp = chord_points(spec, factor)
    if cfg.get("reference"):
        pts, mids = [(v, 1.0) for v in control_v(spec)], {}
    else:
        pts, mids = zone_points(d, spec, cfg.get("drift", True), factor)

    def at(v):
        c, tw = d.section(rj + v)
        c, k = round(c * cosine(cp, v), 4), round(float(cosine(pts, v)), 4)
        tc = thickness_ratio(d, c, k)
        return {"v_mm": v, "radius_mm": rj + v, "chord_mm": c, "twist_deg": tw, "scale": k, "thickness_ratio": tc,
                "thickness_mm": tc * c}
    fine = [at(float(v)) for v in np.arange(pts[0][0], pts[-1][0] + 1e-9, 0.4)]
    worst = max(fine, key=lambda r: r["thickness_ratio"])
    return {"name": name, "spec": cfg["spec"], "knuckle_thickness_mm": spec.thickness_mm, "chord_factor": factor,
            "drift_term": cfg.get("drift", True) and not cfg.get("reference", False),
            "control_points_v_scale": pts, "chord_points_v_factor": cp, "section_middle_off_plane_mm": mids,
            "anchors": [at(v) for v in anchor_v(spec)],
            "zone_radius_mm": [rj + pts[0][0], rj + pts[-1][0]], "affected_span_mm": pts[-1][0] - pts[0][0],
            "max_thickness_ratio": worst["thickness_ratio"], "max_thickness_ratio_radius_mm": worst["radius_mm"],
            "max_scale": max(k for _, k in pts), "max_thickness_mm": max(r["thickness_mm"] for r in fine),
            "span_thickness_ratio_over_0p15_mm": 0.4 * sum(r["thickness_ratio"] > 0.15 for r in fine),
            "span_thickness_ratio_over_0p20_mm": 0.4 * sum(r["thickness_ratio"] > 0.20 for r in fine)}


def airfoil(d, chord_mm: float, scale: float) -> AirfoilDefinition:
    prof = clevis.scaled_profile(d, chord_mm, scale)
    return AirfoilDefinition(f"{d.section_identity}@c{chord_mm:.4f}mm*t{scale:.4f}",
                             f"clevis.scaled_profile, chord {chord_mm:.4f} mm, scale {scale:.4f}",
                             tuple((float(x), float(z)) for x, z in prof), {"chord_mm": chord_mm, "thickness_scale": scale})


def key(row: dict) -> str:
    return f"c{row['chord_mm']:.4f}_k{row['scale']:.4f}"


def blade_design(d, var: dict):
    """The design the BEM sees: the reference planform; for a chord option, with the zone's stations added (chord
    and twist stay linear between stations, as everywhere in this route)."""
    if var["chord_factor"] == 1.0:
        return d
    st = {round(r, 6): (r, c, t) for r, c, t in d.planform.stations}
    st.update({round(a["radius_mm"], 6): (a["radius_mm"], a["chord_mm"], a["twist_deg"]) for a in var["anchors"]})
    return with_changes(d, **{"planform.stations": tuple(st[k] for k in sorted(st))})


def self_check(d) -> dict:
    """The what-if code path must reproduce ``clevis.zone_scale`` exactly when no switch is used."""
    out = {}
    for name in ("CT4", "CT2-t60", "CT2-t56"):
        spec = study.spec_of(name)
        scale_of, ref = clevis.zone_scale(d, spec)
        pts, _ = zone_points(d, spec)
        err = max(abs(a - b) for p, q in zip(pts, ref) for a, b in zip(p, q))
        err = max(err, max(abs(cosine(pts, v) - scale_of(spec.hinge_radius_mm + v)) for v in np.linspace(-40, 32, 145)))
        if err > 1e-12:
            raise RuntimeError(f"zone_points does not reproduce clevis.zone_scale for {name} ({err:g})")
        out[name] = err
    return out


def repo_state(files=()) -> dict:
    """Commit, uncommitted tracked files and the SHA-256 of the named source files at run time (read-only git calls)."""
    import hashlib
    import os
    import subprocess
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=False,
                                    env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}).stdout.strip()
    return {"head": git("rev-parse", "HEAD"), "modified_tracked_files": git("diff", "--name-only", "HEAD").splitlines(),
            "source_sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in files}}


def strength_context() -> dict:
    """Rows of the stored candidate study for the thinner knuckles (screening estimates, exploratory material)."""
    c = json.loads((STORED / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    return {n: {"knuckle_thickness_mm": c[n]["spec"]["thickness_mm"], "tongue_mm": c[n]["spec"]["tongue_mm"],
                "cheek_mm": c[n]["spec"]["cheek_mm"], "lowest_hand_row": c[n]["lowest_hand_row"],
                "sections_mm2": c[n]["sections_mm2"], "matched_load_stress_mpa": c[n]["matched"],
                "sweep_clear_to_deg": c[n]["sweep"]["clear_to_deg"], "sweep_failed_poses_deg": c[n]["sweep"]["failed_poses_deg"],
                "first_blocked_unresolved": c[n]["sweep"]["first_blocked_unresolved"]}
            for n in ("CT4", "CT2", "CT2-t60", "CT2-t56")}


def main():
    d = design()
    check = self_check(d)
    vs = {n: variant(d, n) for n in VARIANTS}
    for v in vs.values():
        for base in ("reference", "CT4"):
            v[f"max_thickness_ratio_minus_{base}"] = v["max_thickness_ratio"] - vs[base]["max_thickness_ratio"]
    out = {"schema_version": 1, "artifact_class": "ct4_zone_blade_variants", "physical_qualification": False,
           "evidence": "geometry of what-if sections; no option here was built as a solid, swept, weighed or strength-checked",
           "repository": repo_state(("pyfoldable/prototype/clevis.py", "pyfoldable/prototype/cad.py")),
           "reference_design_sha256": d.identity, "section_identity": d.section_identity,
           "planform_stations_mm_mm_deg": d.planform.stations,
           "self_check_max_abs_error_against_clevis_zone_scale": check, "variants": vs,
           "strength_context_from_candidates_json": strength_context()}
    (OUT / "zone_variants.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for n, v in vs.items():
        print(f"{n}: max t/c {v['max_thickness_ratio']:.4f} at r {v['max_thickness_ratio_radius_mm']:.1f} mm, max scale "
              f"{v['max_scale']:.4f}, span {v['affected_span_mm']:.1f} mm, >20 % over {v['span_thickness_ratio_over_0p20_mm']:.1f} mm, "
              f"families {len({key(a) for a in v['anchors']})}")
    print("unique families", len({key(a) for v in vs.values() for a in v["anchors"]}))


if __name__ == "__main__":
    main()
