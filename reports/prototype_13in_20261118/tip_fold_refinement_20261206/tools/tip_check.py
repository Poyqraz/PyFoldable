"""The distal tip of B3, T1 and T2 read back from their exported STEP solids: what the hook was and what each alternative changes.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/tip_check.py [B3 T1 T2 ...]

Each ``dis_kanat.step`` is imported again and cut by planes of constant radius over the outer 10 % of the tip radius, 0.25 mm
apart, and at the planform's own stations in that zone. From every cut: leading and trailing edge position, the section's area
and its height. Against that stand the sections the generator *defines* at the same radii (``cad.section_points`` of the design
the solid was built from). Reported per design:

- the largest distance of the solid's leading edge from the defined one: at the planform's stations (there the definition is
  the table itself), and between them outboard and inboard of the last station (there the definition is a straight line between
  two stations and the solid a spline through them: a difference is not a defect by itself);
- whether the leading edge runs one way (a reversal is the hook) and the largest step back;
- affected span against B3 (where the two solids' edges first differ by 0.02 and by 0.10 mm), the largest distance between the
  two skins inside it (both ways);
- plan area, volume, mass, centre and inertia of the outer blade against B3, all read here from the STEP solids with one
  integration (the design records' masses were read with the kernel's fixed-order integral: up to 1 % off on these skins);
- validity: one valid solid, every cut a single closed section, smallest section height and area in the zone.

A CAD reading of exported geometry: not a measurement of a print, and no aerodynamic statement.
Public ``tip_check.json`` holds ratios, differences and counts; millimetre tables and the three figures (plan, side, end view on
one scale) are source-derived and go to ``outputs/private/tip_fold_refinement_20261206/``.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis, mass  # noqa: E402

ZONE = 0.90                    # of the tip radius: the cuts start here
STEP = 0.25


def private_dir(key):
    return ref.context(key)["out"]


def read(key):
    b3d = cad._b3d()
    c = ref.context(key)
    path = c["out"] / "step" / "dis_kanat.step"
    solid = b3d.import_step(str(path))
    d = c["d"]
    tip, last = d.planform.tip_radius_mm, d.planform.stations[-1][0]
    rs = [float(r) for r in np.arange(ZONE * tip, tip - 1e-6, STEP)] + [tip - 0.02]
    rows = []
    for r in rs:
        sec = solid.intersect(b3d.Plane(origin=(0, r, 0), z_dir=(0, 1, 0)))
        faces = [] if sec is None else sec.faces()
        if not faces:
            rows.append((r, np.nan, np.nan, 0.0, 0.0, 0, np.nan, np.nan))
            continue
        v = np.array([[p.X, p.Z] for e in sec.edges() for p in (e.position_at(t) for t in np.linspace(0.0, 1.0, 240))])
        pts = cad.section_points(d, r)
        rows.append((r, v[:, 0].min(), v[:, 0].max(), sum(f.area for f in faces), v[:, 1].max() - v[:, 1].min(), len(faces), pts[:, 0].min(), pts[:, 0].max(),
                     v[:, 1].min(), v[:, 1].max()))
    a = np.array([row[:8] for row in rows], dtype=float)
    zs = np.array([row[8:10] if len(row) > 8 else (np.nan, np.nan) for row in rows], dtype=float)
    at = []                                                        # the planform's own stations in the zone: solid against the table
    for r, *_ in d.planform.stations:
        if ZONE * tip <= r <= tip - 0.02:
            sec = solid.intersect(b3d.Plane(origin=(0, float(r), 0), z_dir=(0, 1, 0)))
            x = np.array([p.X for e in sec.edges() for p in (e.position_at(t) for t in np.linspace(0.0, 1.0, 240))])
            pts = cad.section_points(d, float(r))
            at.append((float(r), abs(x.min() - pts[:, 0].min()), abs(x.max() - pts[:, 0].max())))
    full = json.loads((c["out"] / "alternative_full.json").read_text(encoding="utf-8"))
    solids = solid.solids()
    m = mass.printed(solid, d)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    fixed = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, fixed)            # the kernel's fixed-order integral: what the mass route used before
    P, n = np.array(full["placement"]["pin_point_P"]), np.array(full["placement"]["n_pin_axis"])
    q = np.array(m.cg_mm) - P
    arm = float(np.linalg.norm(q - (q @ n) * n))
    props = {"mass_g": m.mass_g, "cg_from_pin_axis_mm": arm, "inertia_about_pin_axis_g_mm2": float(n @ np.array(m.I) @ n + m.mass_g * arm ** 2),
             "inertia_about_rotor_axis_g_mm2": float(np.array(m.I)[2, 2] + m.mass_g * (m.cg_mm[0] ** 2 + m.cg_mm[1] ** 2)),
             "rotor_polar_inertia_of_the_record_g_mm2": 1e9 * full["mass"]["rotor_polar_inertia_kg_m2"]}
    return {"key": key, "design": c["spec"].name, "tip_mm": tip, "last_station_mm": last, "rows": a, "z": zs, "solid": solid, "d": d,
            "valid": bool(len(solids) == 1 and solids[0].is_valid()), "solids": len(solids), "faces": len(solid.faces()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "volume_mm3": clevis.volume(solid), "props": props, "stations": at,
            "fixed_order_volume_mm3": float(fixed.Mass()), "reach_y_mm": float(solid.bounding_box().max.Y)}


def numbers(x, base=None):
    a, tip, last = x["rows"], x["tip_mm"], x["last_station_mm"]
    r, le, te, area, height, nfaces, le_def, te_def = a.T
    out_ = r > last + 0.1
    in_ = (r < last - 0.5)
    step_back = float(max(0.0, -np.nanmin(np.diff(le))))
    far = r >= 0.96 * tip

    def turns(y, floor=2e-3):
        """How often a curve changes direction along the span (steps smaller than ``floor`` mm are not counted)."""
        d = np.diff(y[far])
        d = d[np.abs(d) > floor]
        return int((np.diff(np.sign(d)) != 0).sum())
    off = (le - le_def)[out_]                                       # signed: how far the edge swings about the held section
    inboard = [row[1] for row in x["stations"] if row[0] < last - 0.1]
    res = {"valid_single_solid": x["valid"], "faces": x["faces"], "cuts": int(len(r)), "cuts_with_one_closed_section": int((nfaces == 1).sum()),
           "solid_ends_at_the_tip_radius": bool(abs(x["reach_y_mm"] - tip) < 0.01),
           "volume_by_the_fixed_order_integral_over_adaptive": x["fixed_order_volume_mm3"] / x["volume_mm3"],
           "leading_edge_swing_about_the_held_section_mm": None if not out_.any() else float(np.nanmax(off) - np.nanmin(off)),
           "leading_edge_off_at_the_stations_inboard_of_the_last_mm": max(inboard, default=None),
           "turning_points_outboard_of_0.96_R": {"leading_edge": turns(le), "trailing_edge": turns(te), "upper_surface": turns(x["z"][:, 1]),
                                                 "what": "changes of direction of each curve along the span, on the cuts; steps under 0.002 mm not counted"},
           "leading_edge_runs_one_way": bool(step_back < 1e-3), "largest_step_back_of_the_leading_edge_mm": step_back,
           "stations_in_the_zone": len(x["stations"]),
           "leading_edge_against_defined_mm": {"at_the_stations": max((row[1] for row in x["stations"]), default=None),
                                               "outboard_of_last_station": None if not out_.any() else float(np.nanmax(np.abs(le - le_def)[out_])),
                                               "between_stations_inboard_of_the_last": float(np.nanmax(np.abs(le - le_def)[in_]))},
           "trailing_edge_against_defined_mm": {"at_the_stations": max((row[2] for row in x["stations"]), default=None),
                                                "outboard_of_last_station": None if not out_.any() else float(np.nanmax(np.abs(te - te_def)[out_])),
                                                "between_stations_inboard_of_the_last": float(np.nanmax(np.abs(te - te_def)[in_]))},
           "last_station_over_tip_radius": last / tip,
           "smallest_section_height_mm": float(np.nanmin(height)), "smallest_section_area_mm2": float(np.nanmin(area)),
           "end_chord_in_plan_mm": float(te[-1] - le[-1])}
    trapezoid = lambda y, x_: float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(x_)))          # noqa: E731
    plan = trapezoid(te - le, r)
    res["plan_area_of_the_zone_mm2"] = plan
    if base is not None:
        b = base["rows"]
        diff = np.maximum(np.abs(le - b[:, 1]), np.abs(te - b[:, 2]))
        first = lambda limit: float(r[diff > limit].min()) if (diff > limit).any() else None      # noqa: E731
        start, clear = first(0.02), first(0.10)
        res["against_B3"] = {"edges_differ_by_0.02_mm_from_radius_over_tip_radius": None if start is None else start / tip,
                             "affected_span_share_of_tip_radius": None if start is None else (tip - start) / tip,
                             "span_share_with_more_than_0.10_mm": None if clear is None else (tip - clear) / tip,
                             "zone_read_from_radius_over_tip_radius": ZONE,
                             "largest_leading_edge_shift_mm": float(np.nanmax(np.abs(le - b[:, 1]))), "largest_trailing_edge_shift_mm": float(np.nanmax(np.abs(te - b[:, 2]))),
                             "plan_area_of_the_zone_ratio": plan / trapezoid(b[:, 2] - b[:, 1], b[:, 0]),
                             "outer_blade_volume_ratio": x["volume_mm3"] / base["volume_mm3"]}
        m, mb = x["props"], base["props"]
        res["against_B3"].update({"outer_mass_g": [mb["mass_g"], m["mass_g"]], "outer_mass_difference_g": m["mass_g"] - mb["mass_g"],
                                  "outer_centre_of_mass_from_pin_axis_ratio": m["cg_from_pin_axis_mm"] / mb["cg_from_pin_axis_mm"],
                                  "outer_inertia_about_pin_axis_ratio": m["inertia_about_pin_axis_g_mm2"] / mb["inertia_about_pin_axis_g_mm2"],
                                  "rotor_mass_difference_g": 2.0 * (m["mass_g"] - mb["mass_g"]),
                                  "rotor_polar_inertia_ratio": 1.0 + 2.0 * (m["inertia_about_rotor_axis_g_mm2"] - mb["inertia_about_rotor_axis_g_mm2"])
                                  / mb["rotor_polar_inertia_of_the_record_g_mm2"],
                                  "mass_route": "the outer blade's STEP solid, adaptive integration, the design's print rule; the last ratio stands on the "
                                                "rotor's polar inertia of B3's record (two outer blades change)"})
    return res


def surface_distance(x, base, start):
    """Largest distance between the two skins outboard of ``start``: points on each solid's sections against the other solid
    (both ways: a smaller tip lies inside the larger one and is at distance zero from it)."""
    b3d = cad._b3d()
    worst = 0.0
    for a, b in ((x, base), (base, x)):
        for r in np.arange(start, a["tip_mm"] - 0.05, 1.0):
            sec = a["solid"].intersect(b3d.Plane(origin=(0, float(r), 0), z_dir=(0, 1, 0)))
            for e in sec.edges():
                for t in np.linspace(0.0, 1.0, 25):
                    p = e.position_at(t)
                    worst = max(worst, b3d.Vertex(p.X, p.Y, p.Z).distance_to(b["solid"]))
    return worst


def figures(data, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colours = {"B3": "#b06a1c", "T1": "#1f6f9c", "T2": "#2e8b57", "C1": "#7a3e9d"}
    fig, axes = plt.subplots(1, 3, figsize=(17, 6.2))
    for key, x in data.items():
        r, le, te = x["rows"][:, 0], x["rows"][:, 1], x["rows"][:, 2]
        col = colours.get(key, "k")
        axes[0].plot(np.concatenate([le, te[::-1], le[:1]]), np.concatenate([r, r[::-1], r[:1]]), color=col, lw=1.8, label=key)
        axes[1].plot(r, le, color=col, lw=1.8, label=f"{key} leading edge")
        axes[2].fill_between(r, x["z"][:, 0], x["z"][:, 1], color=col, alpha=0.25, label=key)
        axes[2].plot(r, x["z"][:, 0], color=col, lw=1.2)
        axes[2].plot(r, x["z"][:, 1], color=col, lw=1.2)
    last = next(iter(data.values()))["last_station_mm"] if "B3" not in data else data["B3"]["last_station_mm"]
    axes[0].axhline(last, color="#1f6f9c", ls="--", lw=1)
    axes[0].invert_yaxis()
    axes[0].set_aspect("equal")
    axes[0].set_title("Plan: outline of the outer 10 % (equal scales)")
    axes[0].set_xlabel("chordwise x [mm]")
    axes[0].set_ylabel("radius [mm]")
    axes[1].axvline(last, color="#1f6f9c", ls="--", lw=1)
    axes[1].set_title("Leading edge position along the radius")
    axes[1].set_xlabel("radius [mm]")
    axes[1].set_ylabel("x of the leading edge [mm]")
    axes[2].axvline(last, color="#1f6f9c", ls="--", lw=1)
    axes[2].set_title("Side: lowest and highest point of each section")
    axes[2].set_xlabel("radius [mm]")
    axes[2].set_ylabel("z [mm]")
    for a in axes:
        a.grid(alpha=0.25)
        a.legend(fontsize=8)
    fig.suptitle("Distal tip read back from the exported STEP solids. Dashed: where the planform's stations ended in B3 (0.98 R). CAD geometry samples, 0.25 mm apart; "
                 "not a measurement of a print, not an aerodynamic result", fontsize=9)
    fig.tight_layout()
    fig.savefig(folder / "fig_tip_plan_edge_side.png", dpi=150)
    plt.close(fig)
    b3d = cad._b3d()
    fig, axes = plt.subplots(1, len(data), figsize=(5.5 * len(data), 4.2), sharex=True, sharey=True)
    for a, (key, x) in zip(np.atleast_1d(axes), data.items()):
        for back, style in ((6.0, ":"), (3.0, "--"), (1.0, "-."), (0.05, "-")):
            sec = x["solid"].intersect(b3d.Plane(origin=(0, x["tip_mm"] - back, 0), z_dir=(0, 1, 0)))
            for e in sec.edges():
                p = np.array([[q.X, q.Z] for q in (e.position_at(t) for t in np.linspace(0.0, 1.0, 160))])
                a.plot(p[:, 0], p[:, 1], style, color=colours.get(key, "k"), lw=1.4)
        a.set_aspect("equal")
        a.grid(alpha=0.25)
        a.set_title(f"{key}: sections 6, 3, 1 and 0.05 mm inboard of the tip radius")
        a.set_xlabel("x [mm]")
    np.atleast_1d(axes)[0].set_ylabel("z [mm]")
    fig.suptitle("End view of the tip, one scale. CAD geometry samples from the exported STEP solids", fontsize=9)
    fig.tight_layout()
    fig.savefig(folder / "fig_tip_end_view.png", dpi=150)
    plt.close(fig)


def main(keys):
    data = {k: read(k) for k in keys}
    base = data.get("B3")
    public, private = {}, {}
    for k, x in data.items():
        res = numbers(x, None if k == "B3" else base)
        if base is not None and k != "B3" and res["against_B3"]["edges_differ_by_0.02_mm_from_radius_over_tip_radius"] is not None:
            start = res["against_B3"]["edges_differ_by_0.02_mm_from_radius_over_tip_radius"] * x["tip_mm"]
            res["against_B3"]["largest_distance_between_the_skins_mm"] = surface_distance(x, base, start)
        private[k] = {"design": x["design"], "step_sha256": x["sha256"], **res, "outer_blade": x["props"],
                      "stations": [{"r_mm": row[0], "leading_edge_off_mm": row[1], "trailing_edge_off_mm": row[2]} for row in x["stations"]],
                      "sections": [{"r_mm": float(r[0]), "leading_edge_x_mm": float(r[1]), "trailing_edge_x_mm": float(r[2]), "area_mm2": float(r[3]),
                                    "height_mm": float(r[4]), "defined_leading_edge_x_mm": float(r[6])} for r in x["rows"]]}
        public[k] = {"design": x["design"], "step_sha256": x["sha256"],
                     **{kk: v for kk, v in res.items() if kk not in ("plan_area_of_the_zone_mm2", "smallest_section_area_mm2", "end_chord_in_plan_mm", "smallest_section_height_mm")},
                     "every_cut_at_least_1.15_mm_high": bool(res["smallest_section_height_mm"] >= 1.15)}
        if "against_B3" in res:                                    # how far the edges moved in millimetres gives the tip chord: private
            public[k]["against_B3"] = {kk: v for kk, v in res["against_B3"].items() if kk not in (
                "largest_leading_edge_shift_mm", "largest_trailing_edge_shift_mm", "largest_distance_between_the_skins_mm")}
        print(k, json.dumps({kk: v for kk, v in res.items() if kk != "against_B3"}, default=float)[:600], flush=True)
        if "against_B3" in res:
            print("   against B3:", json.dumps(res["against_B3"], default=float)[:700], flush=True)
    doc = {"schema": "pyfoldable.prototype.tip_check/1", "physical_qualification": False,
           "what": "the outer blade's exported STEP solid of each design, imported again and cut by planes of constant radius over the outer 10 % of the tip radius, "
                   "0.25 mm apart and at the planform stations; leading and trailing edge against the sections the generator defines at the same radii",
           "designs": public,
           "private": "section tables in millimetres and the figures: outputs/private/tip_fold_refinement_20261206/ (source-derived tip geometry)",
           "limits": ["a reading of CAD geometry on sampled cuts: not a certified maximum", "no print, no measurement", "no aerodynamic statement: the rotor route's "
                      "stations end at 0.98 of the tip radius and the tip lies outside it"]}
    (ref.HERE / "tip_check.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    ref.PRIVATE.mkdir(parents=True, exist_ok=True)
    (ref.PRIVATE / "tip_check_private.json").write_text(json.dumps(private, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    figures(data, ref.PRIVATE)


if __name__ == "__main__":
    main(sys.argv[1:] or ["B3", "T1", "T2"])
