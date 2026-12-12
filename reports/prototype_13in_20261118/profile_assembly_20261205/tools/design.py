"""Profile reference and solids of the reference joint and its alternatives (``alt.ALTERNATIVES``).

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/design.py profile
    ./venv/bin/python .../design.py solids A1 [--workers 3]     (build, mass, loads, slices, fold, STEP: private)
    ./venv/bin/python .../design.py surface A1                  (the skin check alone, again, into the stored record)
    ./venv/bin/python .../design.py specimen A1                 (the short joint of the alternative and its load case)
    ./venv/bin/python .../design.py aero A1 [--workers 8]       (its zone sections' polars and the rotor at equal thrust: private)

``profile`` needs no CAD kernel: it reads the sections the generator lofts through (source section as reconstructed,
the printable parent, the alternative's thickened section) at the joint's stations in one frame. Station-level values
and overlays are source-derived and go to ``outputs/private/profile_assembly_20261205/``; the record folder gets the
values that follow from the joint alone. ``solids`` measures the built solids against those sections (the loft's own
interpolation error), so the section table is checked against the exported CAD and not only against itself.

Nothing here is a strength bound, an approved speed or a physical result. Physical qualification is false.
"""
import hashlib
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402
from alt import cd  # noqa: E402
import common as cm  # noqa: E402
from pyfoldable.prototype import cad, clevis, clevis_kit, clevis_motion as motion, mass  # noqa: E402
from pyfoldable.prototype.design import MATERIALS  # noqa: E402

HERE, REPO, PRIVATE = alt.HERE, alt.REPO, alt.PRIVATE
G = cd.G


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------------------------------- profile
def section_metrics(prof: np.ndarray, chord: float) -> dict:
    """Maximum thickness and camber with their places, trailing-edge thickness and leading-edge radius of a normalised
    Selig-order section on the shared chord stations. The leading-edge radius is read from the thickness at the three
    stations nearest the nose (r = y_t² / 2x): an estimate, good for comparing sections on the same stations."""
    n = (len(prof) + 1) // 2
    up, lo = prof[:n], prof[::-1][:n]                              # both trailing edge → leading edge
    x, t, cam = up[:, 0], up[:, 1] - lo[:, 1], 0.5 * (up[:, 1] + lo[:, 1])
    i, j = int(np.argmax(t)), int(np.argmax(np.abs(cam - cam[-1] - (cam[0] - cam[-1]) * x)))
    le = float(np.median([(0.5 * t[m]) ** 2 / (2.0 * x[m]) for m in (n - 2, n - 3, n - 4)]))
    return {"thickness_ratio": float(t[i]), "thickness_mm": float(t[i] * chord), "thickness_at_x_over_c": float(x[i]),
            "camber_ratio": float((cam - cam[-1] - (cam[0] - cam[-1]) * x)[j]), "camber_at_x_over_c": float(x[j]),
            "te_thickness_mm": float(t[0] * chord), "le_radius_over_c": le, "le_radius_mm": le * chord}


def stage_profile():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ctx = {k: alt.context(k) for k in alt.ALTERNATIVES}
    c0 = ctx["R0"]
    d, dims = c0["d"], c0["dims"]
    asis = cm.parent(dims, printable=False)                        # the reconstruction at this size, no print change
    rj, R = c0["spec"].hinge_radius_mm, d.planform.tip_radius_mm
    laws = {k: clevis.zone_scale(d, c["spec"]) for k, c in ctx.items()}
    lo = min(p[0][0] for _, p in laws.values()) - 8.0
    hi = max(p[-1][0] for _, p in laws.values()) + 8.0
    grid = np.arange(math.floor(lo), math.ceil(hi) + 1e-9, 0.5)

    def row(key, v):
        r = rj + float(v)
        chord, twist = d.section(r)
        k = laws[key][0](r)
        par, cand, src = cad.printable_profile(d, chord, radius_mm=r), clevis.scaled_profile(d, chord, k, r), cad.base_profile(asis, radius_mm=r)
        n = (len(par) + 1) // 2
        dev_up, dev_lo = (cand[:n, 1] - par[:n, 1]) * chord, (par[n - 1:, 1] - cand[n - 1:, 1]) * chord
        iu = int(np.argmax(np.abs(dev_up)))
        return {"v_mm": float(v), "radius_mm": r, "r_over_R": r / R, "chord_mm": chord, "pitch_deg": twist, "scale": float(k),
                "source": section_metrics(src, asis.section(r)[0]), "parent": section_metrics(par, chord), "candidate": section_metrics(cand, chord),
                "source_chord_mm": asis.section(r)[0], "source_pitch_deg": asis.section(r)[1],
                "deviation_upper_mm": float(dev_up[iu]), "deviation_lower_mm": float(dev_lo[int(np.argmax(np.abs(dev_lo)))]),
                "deviation_at_x_over_c": float(par[iu, 0]), "deviation_over_chord": float(dev_up[iu] / chord),
                "camber_line_change_over_c": float(np.abs(0.5 * (cand[:n, 1] + cand[::-1][:n, 1]) - 0.5 * (par[:n, 1] + par[::-1][:n, 1])).max())}
    private, public = {"stations": {}, "named": {}}, {}
    for key, c in ctx.items():
        s, (scale_of, pts) = c["spec"], laws[key]
        rows = [row(key, v) for v in grid]
        names = ("blend start (inboard)", "root station", "pin", "past the hole", "wall radius", "blend end (outboard)")
        named = [{"station": nm, **row(key, v)} for nm, (v, _) in zip(names, pts)]
        tmm = np.array([r["candidate"]["thickness_mm"] for r in rows])
        slope = np.gradient(tmm, grid)                               # d(max thickness)/dr along the span
        curv = np.gradient(slope, grid)
        h = 0.05
        jump = lambda v: abs((scale_of(rj + v) - 2 * scale_of(rj + v + h) + scale_of(rj + v + 2 * h))             # noqa: E731
                             - (scale_of(rj + v - 2 * h) - 2 * scale_of(rj + v - h) + scale_of(rj + v))) / h ** 2
        chord_h = d.section(rj)[0]
        worst = max(named, key=lambda r: r["deviation_upper_mm"])
        par_pin = named[2]["parent"]
        # public: what follows from the joint alone. Scales, blend lengths scaled with the chord, slopes and curvatures in millimetres would
        # give the source blade's chord or thickness at the hinge station back, so they stay in the private summary; ratios to R0 are public
        summary = {
            "name": s.name, "what": alt.ALTERNATIVES[key]["what"], "joint_sha256": clevis.identity(d, s),
            "blend_law": s.blend, "knuckle_thickness_mm": s.thickness_mm, "tongue_mm": s.tongue_mm, "cheek_mm": s.cheek_mm,
            "hole_relief_mm": s.hole_relief_mm,
            "transition_mm": [s.zone_in_mm, s.zone_out_mm] if "zone_in_mm" in alt.ALTERNATIVES[key]["changes"] else
            "the issued joint's blend lengths scaled with the local chord (private: station-level)",
            "camber_line_change_over_c_max": max(r["camber_line_change_over_c"] for r in rows),
            "pitch_change_deg": 0.0, "chordwise_fade": "the thickening fades to nothing over the last quarter of the chord: the trailing edge keeps its printable thickness",
        }
        private["stations"][key] = rows
        private["named"][key] = named
        private.setdefault("summary", {})[key] = {
            **summary, "thickness_scale_max": max(k for _, k in pts), "thickness_scale_at_wall_radius": pts[4][1],
            "transition_inboard_mm": s.zone_in_mm, "transition_outboard_mm": s.zone_out_mm, "thickened_span_mm": pts[-1][0] - pts[0][0],
            "largest_thickness_slope_mm_per_mm": float(np.abs(slope).max()),
            "largest_thickness_second_derivative_per_mm": float(np.abs(curv).max()),
            "scale_second_derivative_jump_at_blend_ends_per_mm2": [float(jump(pts[0][0])), float(jump(pts[-1][0]))],
            "chord_at_hinge_mm": chord_h, "transition_inboard_over_chord": s.zone_in_mm / chord_h,
            "transition_outboard_over_chord": s.zone_out_mm / chord_h, "thickened_span_over_R": (pts[-1][0] - pts[0][0]) / R,
            "largest_deviation_each_side_mm": worst["deviation_upper_mm"], "largest_deviation_over_chord": worst["deviation_over_chord"],
            "thickness_ratio_max": max(r["candidate"]["thickness_ratio"] for r in rows),
            "parent_thickness_ratio_at_pin": par_pin["thickness_ratio"], "parent_thickness_at_pin_mm": par_pin["thickness_mm"],
            "zone_points": pts}
        public[key] = summary
    r0 = private["summary"]["R0"]
    for key in public:                                             # against the reference: values that follow from the joint alone
        p = private["summary"][key]
        public[key]["against_R0"] = {
            "skin_at_the_pin_each_side_mm": 0.5 * (p["knuckle_thickness_mm"] - r0["knuckle_thickness_mm"]),      # half the difference of the knuckle thicknesses
            "largest_thickness_ratio": p["thickness_ratio_max"] / r0["thickness_ratio_max"],
            "steepest_spanwise_thickness_change": p["largest_thickness_slope_mm_per_mm"] / r0["largest_thickness_slope_mm_per_mm"],
            "largest_spanwise_curvature_of_the_thickness": p["largest_thickness_second_derivative_per_mm"] / r0["largest_thickness_second_derivative_per_mm"],
            "curvature_jump_at_the_blend_ends": max(p["scale_second_derivative_jump_at_blend_ends_per_mm2"]) / max(r0["scale_second_derivative_jump_at_blend_ends_per_mm2"]),
            "thickened_span": "longer" if p["thickened_span_mm"] > r0["thickened_span_mm"] + 1e-6 else "the same"}
    src = json.loads((cm.HERE / "source_geometry.json").read_text(encoding="utf-8"))
    provenance = {
        "kind": "inferred reconstruction from a manufacturer's station table and two named section families: not measured coordinates, not an imported "
                "B-rep, not a template profile",
        "source_file": src["source"]["file"], "source_file_sha256": src["source"]["sha256"], "sections_used": src["sections_used"],
        "conventions": src["conventions"], "check_against_file": src["check_against_file"]["check_reading"] if "check_reading" in src["check_against_file"] else src.get("check_reading"),
        "what_is_inferred": ["the section shape between the file's two named sections (linear blend in radius: the file names no law)",
                             "the second section (the file's own note names it as equivalent to NACA 4412)",
                             "the thickness rule (scaled about the camber line to the table's ratio)",
                             "everything inboard of the hub transition (a placeholder hub)"],
        "frames": {"blade": "x toward the trailing edge, y along the span from the rotor axis, z up (thrust side); units mm, degrees",
                   "rotor_axis": "z through the origin; the second blade is the first turned 180 deg about z (not a mirror image)",
                   "rotation": "leading edge at -x on the +y blade: the rotor turns counter-clockwise seen from +z",
                   "hinge": "origin on the pin axis at the tongue's mid plane; u along the chord line (e1), v along the span, w the pin axis (blade normal at the hinge)"},
        "lengths": {"rotor_diameter_mm": 2.0 * R, "tip_radius_mm": R, "hinge_radius_mm": rj, "hub_radius_mm": d.hub_radius_mm,
                    "blade_radial_span_mm": R - d.hub_radius_mm, "inner_span_mm": rj - d.hub_radius_mm, "outer_span_mm": R - rj,
                    "note": "the blade's stations end at 0.98 of the source tip radius scaled to this size; lengths are radial, from the rotor axis"},
        "scale_from_source": dims.scale, "parent_design": d.name, "parent_design_sha256": d.identity,
        "print_changes_of_the_parent": src["baselines"]["printable"]["manufacturing_changes"]}
    dump(PRIVATE / "profile_stations.json", {"schema": "pyfoldable.prototype.profile_reference/1", "physical_qualification": False,
                                             "provenance": provenance, **private})
    dump(HERE / "profile_summary.json", {"schema": "pyfoldable.prototype.profile_summary/1", "physical_qualification": False,
                                         "provenance": {k: provenance[k] for k in ("kind", "source_file", "source_file_sha256", "what_is_inferred", "frames", "lengths",
                                                                                   "scale_from_source", "parent_design", "parent_design_sha256")},
                                         "station_values": "private (source-derived): outputs/private/profile_assembly_20261205/profile_stations.json",
                                         "alternatives": public})
    # ---- figures (all private): the blend laws, section overlays, spanwise curves
    col = dict(zip(ctx, ("#555555", "#4c78a8", "#54a24b", "#e45756", "#f58518", "#b279a2", "#9d755d", "#72b7b2")))     # one colour per design, in order
    fig, axes = plt.subplots(3, 1, figsize=(9, 8.5), sharex=True)
    for key in ctx:
        rows = private["stations"][key]
        v = np.array([r["v_mm"] for r in rows])
        k = np.array([r["scale"] for r in rows])
        axes[0].plot(v, k, color=col[key], label=key)
        axes[1].plot(v, np.gradient(k, v), color=col[key])
        axes[2].plot(v, np.gradient(np.gradient(k, v), v), color=col[key])
    for ax, lab in zip(axes, ("thickness scale k", "dk/dv [1/mm]", "d²k/dv² [1/mm²]")):
        ax.set_ylabel(lab)
        ax.grid(alpha=0.3)
        ax.axvline(0.0, color="k", lw=0.5)
    axes[0].legend(ncol=4, fontsize=8)
    axes[2].set_xlabel("v: distance from the hinge radius along the span [mm]")
    fig.suptitle("Thickness scale of the blade section around the knuckle, its slope and its second derivative (design values, no print) · private", fontsize=9)
    fig.tight_layout()
    PRIVATE.mkdir(parents=True, exist_ok=True)
    fig.savefig(PRIVATE / "blend_laws.png", dpi=110)             # the scale gives the parent's thickness at the hinge back: private
    plt.close(fig)
    for key, c in ctx.items():
        fig, axes = plt.subplots(2, 3, figsize=(15, 6.5))
        for ax, nm in zip(axes.ravel(), private["named"][key]):
            r, chord, k = nm["radius_mm"], nm["chord_mm"], nm["scale"]
            for prof, cc, lab, ls in ((cad.base_profile(asis, radius_mm=r), "#999999", "source section (reconstructed)", ":"),
                                      (cad.printable_profile(d, chord, radius_mm=r), "#222222", "printable parent", "-"),
                                      (clevis.scaled_profile(d, chord, k, r), col[key] if key != "R0" else "#f58518", key, "-")):
                ax.plot(prof[:, 0] * chord, prof[:, 1] * chord, color=cc, ls=ls, lw=1.1, label=lab)
            ax.set_aspect("equal")
            ax.set_title(f"{nm['station']}: r = {r:.1f} mm, k = {k:.3f}, t/c {nm['parent']['thickness_ratio']:.3f} → {nm['candidate']['thickness_ratio']:.3f}", fontsize=8)
            ax.grid(alpha=0.3)
        axes[0, 0].legend(fontsize=7)
        fig.suptitle(f"{key} · {c['spec'].name} · sections in the section's own chord frame [mm] · private: source-derived", fontsize=9)
        fig.tight_layout()
        fig.savefig(PRIVATE / f"sections_{key}.png", dpi=110)
        plt.close(fig)
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
    for key in ctx:
        rows = private["stations"][key]
        r = np.array([x["radius_mm"] for x in rows])
        t = np.array([x["candidate"]["thickness_mm"] for x in rows])
        axes[0].plot(r, [x["candidate"]["thickness_ratio"] for x in rows], color=col[key], label=key)
        axes[1].plot(r, t, color=col[key])
        axes[2].plot(r, np.gradient(np.gradient(t, r), r), color=col[key])
    rows = private["stations"]["R0"]
    r = [x["radius_mm"] for x in rows]
    axes[0].plot(r, [x["parent"]["thickness_ratio"] for x in rows], "k--", lw=0.8, label="printable parent")
    axes[0].plot(r, [x["source"]["thickness_ratio"] for x in rows], "k:", lw=0.8, label="source (reconstructed)")
    axes[1].plot(r, [x["parent"]["thickness_mm"] for x in rows], "k--", lw=0.8)
    for ax, lab in zip(axes, ("max thickness / chord", "max thickness [mm]", "spanwise curvature of the thickness [1/mm]")):
        ax.set_ylabel(lab)
        ax.grid(alpha=0.3)
    axes[0].legend(ncol=3, fontsize=8)
    axes[2].set_xlabel("radius [mm]")
    fig.suptitle("Spanwise thickness of the joint zone: the alternatives against the parent · private: source-derived", fontsize=9)
    fig.tight_layout()
    fig.savefig(PRIVATE / "spanwise_thickness.png", dpi=110)
    plt.close(fig)
    for key, p in private["summary"].items():
        print(key, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items() if k not in ("what", "zone_points", "chordwise_fade", "name")}, flush=True)


# --------------------------------------------------------------------------------------------------- solids
def surface_check(d, spec, joint, per_slice: int = 72) -> dict:
    """Largest distance of the defined sections from the built solids' skin, between the loft's own stations: in the two
    blends and on the plain blade beside them. Points of each defined section are measured against the B-rep's faces
    by the CAD kernel (no tessellation in the number), so this is the loft's own interpolation error."""
    b3d = cad._b3d()
    scale_of, pts = clevis.zone_scale(d, spec)
    rj, Rw = spec.hinge_radius_mm, spec.wall_radius_mm
    spans = {"plain blade inboard of the blend": ("inner", pts[0][0] - 14.0, pts[0][0] - 1.0),
             "inboard blend": ("inner", pts[0][0] + 0.5, -(Rw + spec.root_length_mm) - 1.0),
             "outboard blend": ("outer", Rw + 1.5, pts[-1][0] - 0.5),
             "plain blade outboard of the blend": ("outer", pts[-1][0] + 1.0, pts[-1][0] + 14.0)}
    skin = {k: b3d.Shell(joint[k].faces()) for k in ("inner", "outer")}
    out = {"method": "defined section points against the solid's faces (BRepExtrema), no tessellation", "points_per_slice": per_slice, "spans": {}}
    for name, (part, v0, v1) in spans.items():
        worst, rows = 0.0, []
        for v in np.linspace(v0, v1, 7)[1:-1] + 0.37:                # off the loft's own stations
            r = rj + float(v)
            sec = clevis.scaled_section(d, r, scale=scale_of(r))
            idx = np.unique(np.linspace(0, len(sec) - 1, per_slice).round().astype(int))
            dist = np.array([b3d.Vertex(*map(float, sec[i])).distance_to(skin[part]) for i in idx])
            rows.append({"v_mm": float(v), "points": int(len(idx)), "largest_mm": float(dist.max()), "p95_mm": float(np.percentile(dist, 95)),
                         "at_x_over_c_index": int(idx[int(np.argmax(dist))])})
            worst = max(worst, float(dist.max()))
        out["spans"][name] = {"part": part, "largest_mm": worst, "slices": rows}
    out["largest_mm"] = max(s["largest_mm"] for s in out["spans"].values())
    return out


def stage_surface(key: str):
    """The skin check alone, written into the alternative's stored record (the solids are built again; nothing else is touched)."""
    c = alt.context(key)
    path = c["out"] / "alternative_full.json"
    res = json.loads(path.read_text(encoding="utf-8"))
    joint = clevis.build(c["d"], c["spec"])
    res["surface_check"] = surface_check(c["d"], c["spec"], joint)
    dump(path, res)
    print(key, "skin check", {n: round(s["largest_mm"], 4) for n, s in res["surface_check"]["spans"].items()}, flush=True)


def _stub_job(a):
    j = G["stub"]
    return a, [clevis.contact(j["inner"], clevis.outer_at(j, a), G["stub_inner_v"])]


def stage_solids(key: str, workers: int):
    c = alt.context(key)
    d, spec, out = c["d"], c["spec"], c["out"]
    errs = clevis.validate(d, spec)
    if errs:
        raise SystemExit(f"{key}: {errs}")
    res = {"schema": "pyfoldable.prototype.alternative/1", "physical_qualification": False, "key": key, "name": spec.name,
           "what": alt.ALTERNATIVES[key]["what"], "joint_sha256": clevis.identity(d, spec), "parent_design_sha256": d.identity,
           "spec": spec.__dict__ | {"thickness_mm": spec.thickness_mm}}
    t0 = time.time()
    joint = clevis.build(d, spec)
    res["build_seconds"] = time.time() - t0
    print(f"{key}: built in {res['build_seconds']:.0f} s", flush=True)
    b3d = cad._b3d()
    fr, meta = joint["meta"]["frame"], joint["meta"]
    P, n = np.array(fr["P"]), np.array(fr["n"])
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    pivot = clevis_kit.pivot_solids(joint, alt.PIVOT)
    printed = {k: mass.printed(joint[k], d) for k in ("inner", "outer", "hub")}
    steel = {k: mass.steel(s) for k, s in pivot.items()}
    blade = mass.combine([printed["inner"], printed["outer"], *steel.values()])
    blade2 = mass.combine([mass.printed(turn(joint[k]), d) for k in ("inner", "outer")] + [mass.steel(turn(s)) for s in pivot.values()])
    rotor = mass.combine([blade, blade2, printed["hub"]])
    res["mass"] = {"inner_g": printed["inner"].mass_g, "outer_g": printed["outer"].mass_g, "hub_g": printed["hub"].mass_g,
                   "pivot_g": {k: p.mass_g for k, p in steel.items()}, "pivot_total_g": sum(p.mass_g for p in steel.values()),
                   "blade_half_g": blade.mass_g, "blade_half_cg_mm": list(blade.cg_mm), "other_half_g": blade2.mass_g, "other_half_cg_mm": list(blade2.cg_mm),
                   "outer_cg_mm": list(printed["outer"].cg_mm), "rotor_g": rotor.mass_g, "rotor_cg_mm": list(rotor.cg_mm),
                   "rotor_polar_inertia_kg_m2": float(rotor.inertia_about((0.0, 0.0, 0.0))[2, 2]) * 1e-9,
                   "outer_inertia_about_pin_axis_g_mm2": float(n @ printed["outer"].inertia_about(P) @ n),
                   "method": printed["outer"].method,
                   "note": "design mass model: printed parts by the declared wall/infill rule; the pivot as steel on its drawn envelopes (the sleeve drawn solid "
                           "stands for sleeve and screw shank; the nut as a round of its corner diameter): estimates, nothing weighed. The two halves are one "
                           "blade turned 180 deg, so their difference is zero by construction: the real imbalance is a print and hardware scatter to be weighed"}
    res["surface"] = clevis.surface_report(d, spec)
    res["surface_check"] = surface_check(d, spec, joint)
    res["hole_relief"], res["seat"] = meta.get("hole_relief"), meta.get("seat")
    res["seat_support"] = {"washer_12mm": clevis.seat_support(joint, 6.0), "washer_10mm": clevis.seat_support(joint, 5.0)}
    res["straight_bearing_mm"] = {"tongue": spec.tongue_mm - 2.0 * spec.hole_relief_mm, "cheek_each": spec.cheek_mm - spec.hole_relief_mm,
                                  "ligament_tongue_tab_mm": spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm,
                                  "ligament_at_chamfer_mouth_mm": spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm - spec.hole_relief_mm,
                                  "note": "straight bore left between the entry chamfers; the ligament is the tab's ring around the hole, at the bore and at the chamfer's mouth"}
    # ---- loads at the reference candidate's speeds and aerodynamic resultant: the mass and its place are this alternative's own
    base = alt.base_record(c)
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    res["loads"] = {}
    for name, entry in base["loads"].items():
        ar = entry.get("aero_resultant")
        ld = clevis.loads(joint, entry["rpm"], aero_force_n=ar["force_n"], aero_moment_nmm=ar["moment_about_point_nmm"])
        hand = [{"key": r["key"], "label": r["label"], "stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"],
                 "utilisation_with_safety_factor": sf * r["stress_mpa"] / r["allowable_mpa"]} for r in clevis.strength(joint, ld)] if ld["seated"] else []
        res["loads"][name] = {"rpm": entry["rpm"], **{k: ld[k] for k in ("cf_force_n", "pin_force_inplane_n", "pin_axial_force_n", "pin_couple_nmm", "seating_moment_nmm",
                                                                         "seated", "stop_force_n", "stop_lever_mm", "outer_mass_g")},
                              "hand_rows": hand, "aero": "the reference candidate's stored resultant at this speed (its own sections' polars): not recomputed for this skin"}
    res["safety_factor"], res["material"] = sf, {k: mat[k] for k in mat if "mpa" in k}
    dump(out / "alternative_full.json", res)
    # ---- STEP: the parts in the rotor frame, the pivot's drawn envelopes, the placement the assembly needs
    step = out / "step"
    step.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, shape in {"ic_kanat": joint["inner"], "dis_kanat": joint["outer"], "gobek": joint["hub"]}.items():
        path = step / f"{name}.step"
        b3d.export_step(shape, str(path))
        bb = shape.bounding_box()
        files[path.name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "volume_mm3": clevis.volume(shape),
                            "solids": len(shape.solids()), "bounds_mm": [[bb.min.X, bb.min.Y, bb.min.Z], [bb.max.X, bb.max.Y, bb.max.Z]]}
    hw = clevis_kit.PIVOT_HARDWARE[alt.PIVOT]
    res["files"] = files
    res["placement"] = {"units": "mm", "pin_point_P": list(P), "e1_chord": list(fr["e1"]), "e2_span": list(fr["e2"]), "n_pin_axis": list(n),
                        "fold_sign": spec.fold, "design_travel_deg": meta["design_travel_deg"], "knuckle_thickness_mm": spec.thickness_mm,
                        "hole_diameter_mm": spec.hole_diameter_mm, "second_blade": "the first turned 180 deg about the rotor axis z", "hardware": hw,
                        "stack_along_n_mm": {"head_side_knuckle_face": -0.5 * spec.thickness_mm, "nut_side_knuckle_face": 0.5 * spec.thickness_mm,
                                             "sleeve_length": spec.thickness_mm + hw["sleeve"]["length_over_knuckle_mm"]["nominal"]}}
    dump(out / "alternative_full.json", res)
    # ---- the fold: full blades against their own inner body (1 deg), reach of the rest of the rotor, the short joint
    G.update(full=joint, full_v=clevis.volume(joint["outer"]))
    sw = cd.parallel_sweep("full", workers)
    res["nominal_fold"] = {k: sw[k] for k in ("clear_to_deg", "first_contact_deg", "failed_poses_deg", "step_deg", "stop_engages", "law_travel_deg") if k in sw}
    fixed = (("hub", joint["hub"]), ("opposite inner blade", turn(joint["inner"]))) + tuple((f"opposite {k}", turn(s)) for k, s in pivot.items())
    reach = motion.rotor_reach(joint, fixed, hw["sleeve"]["outer_diameter_mm"])
    res["rotor_reach"] = reach
    folded = clevis.outer_at(joint, spec.fold * sw["clear_to_deg"])
    boxes = [s.bounding_box() for s in (joint["inner"], folded, joint["hub"], turn(joint["inner"]), turn(folded), *pivot.values(), *(turn(s) for s in pivot.values()))]
    open_boxes = [s.bounding_box() for s in (joint["inner"], joint["outer"], joint["hub"], turn(joint["inner"]), turn(joint["outer"]), *pivot.values(),
                                             *(turn(s) for s in pivot.values()))]
    env = lambda bs: [max(b.max.X for b in bs) - min(b.min.X for b in bs), max(b.max.Y for b in bs) - min(b.min.Y for b in bs),      # noqa: E731
                      max(b.max.Z for b in bs) - min(b.min.Z for b in bs)]
    res["envelope_mm"] = {"open_xyz": env(open_boxes), "folded_xyz": env(boxes), "folded_at_deg": sw["clear_to_deg"],
                          "note": "axis-aligned boxes in the rotor frame: x chordwise, y along the blades, z along the rotor axis; both blades at the end of the checked fold. "
                                  "The kernel's boxes of spline skins are loose by tenths of a millimetre: SolidWorks' extreme points are the figures to quote"}
    b3d.export_step(b3d.Compound([joint["inner"], folded, joint["hub"], turn(joint["inner"]), turn(folded)]), str(step / "rotor_katli_govdeler.step"))
    dump(out / "alternative_full.json", res)
    stub = clevis.build(d, spec, stub_mm=cd.STUB_MM)
    G.update(stub=stub, stub_inner_v=clevis.volume(stub["inner"]))
    with Pool(workers) as pool:
        pre = dict(pool.map(_stub_job, clevis.sweep_angles(stub, 1.0), chunksize=1))
    ssw = clevis.sweep(stub, step_deg=1.0, precomputed=pre)
    res["short_joint_sweep"] = {k: ssw[k] for k in ("clear_to_deg", "first_contact_deg", "failed_poses_deg", "step_deg") if k in ssw} | {"stub_mm": list(cd.STUB_MM)}
    res["seconds"] = time.time() - t0
    dump(out / "alternative_full.json", res)
    print(f"{key}: rotor {rotor.mass_g:.1f} g, outer {printed['outer'].mass_g:.2f} g, skin check {res['surface_check']['largest_mm']:.3f} mm, "
          f"fold clear to {sw['clear_to_deg']:.2f} (first contact {sw['first_contact_deg']}), short joint {ssw['clear_to_deg']:.2f}, "
          f"within reach {reach['within_reach']}, {res['seconds']:.0f} s", flush=True)


# --------------------------------------------------------------------------------------------------- specimen
def stage_specimen(key: str):
    """The alternative's short joint and its load case, as ``rotor_loads_20261203/tools/variant.py`` makes a variant's."""
    sys.path.insert(0, str(REPO / "reports/prototype_13in_20261118/rotor_loads_20261203/tools"))
    import load_case
    import specimen
    c = alt.context(key)
    record = alt.base_record(c)
    record.pop("specimen", None)
    if not (c["priv"] / "candidate_full.json").exists():
        (c["priv"] / "candidate_full.json").write_text(json.dumps(record), encoding="utf-8")
    cd.setup = lambda _argv: c
    specimen.main(alt.BASE)
    load_case.main(alt.BASE, check=False, hardware=alt.PIVOT)


# --------------------------------------------------------------------------------------------------- aero
def stage_aero(key: str, workers: int):
    """The alternative's own zone sections through the pinned XFOIL route and the rotor at equal thrust, as ``candidate.py``
    does for a candidate. The polar tables go to a copy of the private store (the earlier records name the store's hash)."""
    import shutil
    store = PRIVATE / "polars_profile_assembly.json"
    if not store.exists():
        PRIVATE.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cm.POLARS, store)
    cm.POLARS = store
    c = {**alt.context(key), "workers": workers}
    res = {}
    cd.stage_polars(c, res)
    cd.stage_aero(c, res)
    dump(c["out"] / "aero_full.json", {"schema": "pyfoldable.prototype.alternative_aero/1", "physical_qualification": False, "key": key,
                                        "name": c["spec"].name, **res})


def main(argv):
    workers = int(next((argv[i + 1] for i, a in enumerate(argv) if a == "--workers"), 3))
    keys = [a for a in argv[1:] if a in alt.ALTERNATIVES]
    if argv[0] == "profile":
        stage_profile()
    elif argv[0] == "solids":
        for k in keys:
            stage_solids(k, workers)
    elif argv[0] == "surface":
        for k in keys:
            stage_surface(k)
    elif argv[0] == "specimen":
        for k in keys:
            stage_specimen(k)
    elif argv[0] == "aero":
        for k in keys:
            stage_aero(k, workers)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
