"""F1S as first printed versus F1S-R1 (stop nose and pad tied into their bosses): the stop-root patches measured on
the solids, the screening estimates and the equilibrium bound at the reference load, the fold, and a figure.
The speeds are preliminary screening estimates, except ``at_most_rpm_by_equilibrium`` (see ``strength``).

    python f1s_stop_root.py <output folder>          (from the repository root, with the [cad] extra)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from pyfoldable.prototype import cad, checks, design as pd, explore, loads, mass, printed_pin as pp, strength, study


def main(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    root, out = Path.cwd(), Path(out)
    b3d = cad._b3d()
    f1s = pd.with_changes(explore.candidate_design(pd.default_design(root), root, study.F1S_PARAMS), name="13in-F1S")
    r1 = pd.with_changes(explore.candidate_design(pd.default_design(root), root, study.F1S_R1_PARAMS), name="13in-F1S-R1")
    res, built = {}, {}
    for d in (f1s, r1):
        parts = cad.build(d)
        built[d.name] = parts
        mp = mass.properties(parts)
        ld = loads.deployed(mp["distal"], d, parts.meta, study.SIZING_RPM)
        rows = strength.checks(ld, d, parts.meta)
        sw = checks.sweep(parts)
        gov = strength.governing(rows)
        x0, x1 = parts.meta["stop_x_mm"]
        c = d.connection
        res[d.name] = {
            "design_sha256": d.identity, "kit_sha256": pp.demo_identity(d), "stop_tie": c.stop_tie,
            "distal_mass_g": mp["distal"].mass_g, "blade_mass_g": mp["blade"].mass_g,
            "cf_force_n": float(np.hypot(*ld["centrifugal_force_n"][:2])), "cf_moment_about_pin_nmm": ld["deploy_moment_nmm"],
            "seated_by_centrifugal_load": ld["seated"], "stop_force_n": ld["stop_force_n"], "stop_lever_mm": ld["stop_lever_mm"],
            "pin_force_n": ld["pin_force_inplane_n"], "pin_couple_nmm": ld["pin_couple_inplane_nmm"],
            "stop_root_measured": parts.meta["stop_root"], "nose_column_mm2": (x1 - x0) * c.nose_depth_mm,
            "stop_root_mean_traction": strength.stop_root_mean_traction(ld, d, parts.meta),
            "pad_face_mm2": (x1 - x0) * (parts.meta["stop_z_mm"][1] - parts.meta["stop_z_mm"][0]),
            "strength_at_reference": {r["key"]: {k: r[k] for k in ("stress_mpa", "allowable_mpa", "margin", "rpm_limit")}
                                      for r in rows},
            "governing": gov["key"], "rpm_limit_sf2": gov["rpm_limit"],
            "fold": {k: sw[k] for k in ("required_travel_deg", "body_clear_to_deg", "folded_stop_deg", "full_travel_clear",
                                        "full_travel_clear_with_play", "min_gap_mm", "min_gap_angle_deg")},
            "play": {k: v for k, v in checks.joint_play(d).items() if isinstance(v, (int, float))},
            "lugs_mm": list(d.lug_thicknesses_mm), "pin_mm": c.pin_diameter_mm, "hole_mm": d.hole_diameter_mm,
            "boss_radius_mm": c.boss_radius_mm, "relief_radius_mm": d.relief_radius_mm, "offset_mm": c.axial_offset_mm,
            "hinge_radius_mm": c.hinge_radius_mm,
            "reference": {"rpm": study.SIZING_RPM, "material": d.print_model.material,
                          "safety_factor": d.operating.safety_factor, "loads": "centrifugal only, no aerodynamic force"},
        }
    # the archived candidates: the stop-nose-root limit as published (full nose column assumed) and as measured
    archived = {}
    for name, params in (("B", study.B_PARAMS), ("E", study.E_PARAMS), ("F1", study.F1_PARAMS), ("F1S", study.F1S_PARAMS),
                         ("F1S-R1", study.F1S_R1_PARAMS)):
        d = explore.candidate_design(pd.default_design(root), root, params)
        parts = built[f"13in-{name}"] if f"13in-{name}" in built else cad.build(d)
        ld = loads.deployed(mass.properties(parts)["distal"], d, parts.meta, study.SIZING_RPM)
        rows = {r["key"]: r for r in strength.checks(ld, d, parts.meta)}
        x0, x1 = parts.meta["stop_x_mm"]
        c, mat = d.connection, pd.MATERIALS[d.print_model.material]
        lever = parts.meta["nose_z_mm"][1] - 0.5 * sum(parts.meta["stop_z_mm"])
        assumed = 6 * ld["stop_force_n"] * lever / ((x1 - x0) * c.nose_depth_mm ** 2)
        mean = strength.stop_root_mean_traction(ld, d, parts.meta)
        archived[name] = {
            "nose_root_measured_mm2": parts.meta["stop_root"]["nose"]["area_mm2"],
            "nose_column_assumed_mm2": (x1 - x0) * c.nose_depth_mm,
            "pad_root_measured_mm2": parts.meta["stop_root"]["pad"]["area_mm2"],
            "nose_root_published_rpm": study.SIZING_RPM * (mat["tensile_xy_mpa"] / (d.operating.safety_factor * assumed)) ** 0.5,
            "nose_root_screening_estimate_rpm": rows["stop_nose_root"]["rpm_limit"],
            "nose_root_screening_estimate_mpa": rows["stop_nose_root"]["stress_mpa"],
            "nose_root_mean_traction_at_least_mpa": mean["nose"]["mean_traction_mpa"],
            "nose_root_at_most_rpm_by_equilibrium": mean["nose"]["rpm_where_it_reaches_shear_allowable"],
            "pad_root_screening_estimate_rpm": rows["stop_pad_root"]["rpm_limit"],
            "pad_root_at_most_rpm_by_equilibrium": mean["pad"]["rpm_where_it_reaches_shear_allowable"],
            "governing": strength.governing(list(rows.values()))["key"]}
    res["archived_candidates_stop_root"] = archived
    (out / "f1s_stop_root.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")

    # horizontal sections through the stop blocks, each at a height where only the tie can join block and body
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 10.5))
    for col, d in enumerate((f1s, r1)):
        parts, c = built[d.name], d.connection
        (p0, p1), (q0, _) = d.lug_bands_mm
        px, py = parts.pin_axis
        nose_top = parts.meta["nose_z_mm"][1]
        for row, (label, solid, z, color, key) in enumerate((
                ("distal, stop nose", parts.distal, 0.5 * (q0 + nose_top), "#e45756", "nose"),
                ("proximal, stop pad", parts.meta["proximal_blade"], p1 - 0.5, "#4c78a8", "pad"))):   # above the fin
            ax = axes[row, col]
            s = solid & cad._box(b3d, px - 14, px + 10, py - 9, py + 9, z - 0.01, z + 0.01)
            polys = []
            for sol in s.solids():
                v, t = sol.tessellate(0.02, 0.2)
                p = np.array([[q.X, q.Y] for q in v])
                polys += [p[list(k)] for k in t]
            ax.add_collection(PolyCollection(polys, facecolors=color, edgecolors="none"))
            th = np.linspace(0, 2 * np.pi, 200)
            ax.plot(px + d.relief_radius_mm * np.cos(th), py + d.relief_radius_mm * np.sin(th), "k--", lw=0.8)
            ax.plot(px, py, "k+", ms=10)
            ax.axhline(py, color="k", lw=0.5, ls=":")
            a = parts.meta["stop_root"][key]["area_mm2"]
            st = res[d.name]["strength_at_reference"]["stop_nose_root" if key == "nose" else "stop_pad_root"]
            ax.set_title(f"{d.name}: {label}, section at z = {z:.2f} mm\nfused patch {a:.1f} mm²; screening estimate "
                         f"{st['stress_mpa']:.0f} MPa at {study.SIZING_RPM:.0f} rpm (assumed {st['allowable_mpa']:.0f}, SF 2)",
                         fontsize=10)
            ax.set_xlim(px - 14, px + 10)
            ax.set_ylim(py - 9, py + 9)
            ax.set_aspect("equal")
            ax.set_xlabel("x [mm]  (leading edge at −x)")
            ax.set_ylabel("y, span [mm]")
            ax.grid(alpha=0.3)
    fig.suptitle("Open-stop roots: F1S as first printed (left) and F1S-R1 with the stop tie (right). Dashed: relief "
                 "radius about the pin; dotted: joint plane", fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "f1s_stop_root.png", dpi=110)
    plt.close(fig)
    for name in (f1s.name, r1.name):
        r = res[name]
        print(name, r["design_sha256"][:12], r["stop_root_measured"], r["governing"], round(r["rpm_limit_sf2"]))
    for name, r in archived.items():
        print(f"   {name}: nose root published {r['nose_root_published_rpm']:.0f}, screening estimate "
              f"{r['nose_root_screening_estimate_rpm']:.0f}, at most {r['nose_root_at_most_rpm_by_equilibrium']:.0f} rpm; "
              f"pad estimate {r['pad_root_screening_estimate_rpm']:.0f}")


if __name__ == "__main__":
    main(sys.argv[1])
