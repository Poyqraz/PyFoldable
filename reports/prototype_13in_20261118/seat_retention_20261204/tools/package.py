"""The owner-private specimen package of the seat revision: geometry of one revision, drawings, hashes.

    ./venv/bin/python reports/prototype_13in_20261118/seat_retention_20261204/tools/package.py [geometry | verify]

``geometry`` (default) writes ``outputs/private/seat_specimen_20261204/`` (git-ignored: the solids are cut from the
owner's source-derived blade):

- ``step/``: the two printed parts in the assembly frame (the hinge frame, open pose; the files the contact model
  read), the metal pivot S5 as plain round solids, the printed gauge pins and clip, and the open assembly;
- ``stl/``: the two printed parts in their print pose (the specimen's own files) and the gauge pins and clip;
- ``drawings/``: plan of the knuckle and two sections through the pin axis, cut from the solids' meshes, with the
  seat, the 2 mm root, the stack and the smallest sections named;
- ``package.json``: the revision (joint and specimen identity), dimensions, what is nominal and what was measured
  on the solids.

``verify`` (after the slicer projects and the documents are in): SHA-256 of every file (``MANIFEST.json``), every
STEP file reopened by the CAD kernel, every 3MF opened as an archive.

Everything is one revision: the parts are copied from the specimen's own folder and their hashes are checked
against its record first. A design draft: not sliced by the operator, not printed, not measured.
"""
import hashlib
import json
import math
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
NAME = "SB-h231-p8-t20-c18-fwd55-r73-rf2-s13"
SRC = REPO / "outputs/private/source/candidates" / NAME
OUT = REPO / "outputs/private/seat_specimen_20261204"
HARDWARE = "S5"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def cut(v, f, axis: int, value: float) -> np.ndarray:
    """Segments (n, 2, 3) where a triangle mesh crosses the plane coordinate[axis] = value."""
    d = v[:, axis] - value
    s = d[f]
    hit = f[(s.max(axis=1) > 0) & (s.min(axis=1) < 0)]
    out = []
    for tri in hit:
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            sa, sb = d[tri[a]], d[tri[b]]
            if (sa > 0) != (sb > 0):
                pts.append(v[tri[a]] + sa / (sa - sb) * (v[tri[b]] - v[tri[a]]))
        if len(pts) == 2:
            out.append(pts)
    return np.array(out).reshape(-1, 2, 3)


def stack(ax, dim: dict, play: float, shift: float = 0.0, along: str = "u"):
    """The pivot's parts on a section through the pin axis (horizontal: in-plane coordinate, vertical: w)."""
    from matplotlib.patches import Rectangle
    T, hw = dim["T"], dim["hw"]
    z0, z1 = -0.5 * T + shift, 0.5 * T + play + shift
    tw, rw = hw["washer"]["thickness_mm"], 0.5 * hw["washer"]["outer_diameter_mm"]
    parts = (("kovan Ø8", 0.5 * hw["sleeve"]["outer_diameter_mm"], z0, z1, "#9aa0a6"), ("pul Ø12×1", rw, z0 - tw, z0, "#3a3a3a"), ("pul Ø12×1", rw, z1, z1 + tw, "#3a3a3a"),
             ("vida başı", 0.5 * hw["screw"]["head_diameter_mm"], z0 - tw - hw["screw"]["head_height_mm"], z0 - tw, "#6b7280"),
             ("somun", hw["nut"]["across_flats_mm"] / math.sqrt(3.0), z1 + tw, z1 + tw + hw["nut"]["height_mm"], "#6b7280"))
    for _name, r, a, b, col in parts:
        ax.add_patch(Rectangle((-r, a), 2 * r, b - a, facecolor=col, edgecolor="black", linewidth=0.6, alpha=0.55, zorder=3))
    ax.set_xlabel(f"{along} [mm]")
    ax.set_ylabel("w, pim ekseni [mm]")
    return z0, z1


def schematic(path: Path, dim: dict):
    """The axial stack with idealised flat cheeks (numbers only: no blade surface is drawn)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    T, tt, gap, ch, rh, rs = dim["T"], dim["tongue"], dim["axial_gap"], dim["cheek"], dim["hole_r"], dim["seat_r"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True)
    for ax, (play, title) in zip(axes, ((dim["play"], f"anma boşluğu {dim['play']:.2f} mm"), (dim["play_max"], f"en büyük boşluk {dim['play_max']:.2f} mm"))):
        for sg in (-1, 1):
            for side in (-1, 1):                                  # the cheeks, drawn only out to just beyond the seat ring
                x0 = side * rh if side > 0 else -(rs + 1.5)
                ax.add_patch(Rectangle((x0, sg * (0.5 * tt + gap) if sg > 0 else -0.5 * T), rs + 1.5 - rh, ch, facecolor="#4c78a8", alpha=0.55, edgecolor="black", linewidth=0.6))
        for side in (-1, 1):
            ax.add_patch(Rectangle((side * rh if side > 0 else -(rs + 1.5), -0.5 * tt), rs + 1.5 - rh, tt, facecolor="#e45756", alpha=0.55, edgecolor="black", linewidth=0.6))
        z0, z1 = stack(ax, dim, play)
        ax.plot([-rs, rs], [0.5 * T, 0.5 * T], color="black", linewidth=1.6)
        ax.plot([-rs, rs], [-0.5 * T, -0.5 * T], color="black", linewidth=1.6)
        ax.annotate(f"yuva halkası Ø{2 * rs:g}: düz, tam çevre", (rs, 0.5 * T), (rs + 0.4, 0.5 * T + 2.2), fontsize=8, arrowprops={"arrowstyle": "-", "lw": 0.6})
        ax.annotate(f"delik Ø{2 * rh:g}, kovan Ø8,0", (rh, 0.0), (rs + 0.4, -0.2), fontsize=8, arrowprops={"arrowstyle": "-", "lw": 0.6})
        ax.annotate(f"eksenel boşluk {play:.2f}", (0.5 * dim['hw']['washer']['outer_diameter_mm'] - 0.3, 0.5 * T + 0.5 * play), (rs + 0.4, 0.5 * T + 0.9), fontsize=8,
                    arrowprops={"arrowstyle": "->", "lw": 0.6})
        ax.annotate(f"kovan boyu {z1 - z0:.2f} = T {T:.2f} + boşluk", (0.0, 0.5 * (z0 + z1)), (-rs - 1.2, 0.5 * T + 3.6), fontsize=8, arrowprops={"arrowstyle": "-", "lw": 0.6})
        ax.text(-rs - 1.3, 0.5 * (0.5 * tt + gap + 0.5 * T), f"yanak {ch:g}", fontsize=8, va="center")
        ax.text(-rs - 1.3, 0.0, f"dil {tt:g}", fontsize=8, va="center")
        ax.text(-rs - 1.3, 0.5 * tt + 0.5 * gap, f"aralık {gap:g}", fontsize=7, va="center")
        ax.set_xlim(-rs - 1.6, rs + 5.2)
        ax.set_ylim(-0.5 * T - 5.2, 0.5 * T + 5.6)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("pim ekseninden uzaklık [mm]")
    axes[0].set_ylabel("w, pim ekseni [mm]")
    fig.suptitle("Pim ekseninden kesit (şematik: yanaklar düz gösterilmiştir, kanat yüzeyi çizilmemiştir). Geçici donanım S5: ölçüler anma değeridir, "
                 "satın alınmış ya da ölçülmüş parça yoktur", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def geometry():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    from pyfoldable.prototype import cad, clevis_kit, printed_pin as pp
    b3d = cad._b3d()
    fe = SRC / f"fe_{NAME.lower()}"
    record = json.loads((SRC / "specimen/specimen.json").read_text(encoding="utf-8"))
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    rc = json.loads((fe / "rotor_case.json").read_text(encoding="utf-8"))
    for rel, meta in record["files"].items():                    # one revision: the specimen's own files, unchanged
        if sha(SRC / rel) != meta["sha256"]:
            raise SystemExit(f"{rel} is not the file the specimen record names")
    if OUT.exists():
        for sub in ("step", "stl", "drawings"):
            shutil.rmtree(OUT / sub, ignore_errors=True)
    for sub in ("step", "stl", "drawings"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    parts = {}
    for part in ("catal", "dil"):
        shutil.copy2(fe / f"{NAME}_{part}_hinge.step", OUT / "step" / f"{NAME}_{part}_assembly_frame.step")
        shutil.copy2(SRC / "specimen" / f"{NAME}_{part}.stl", OUT / "stl" / f"{NAME}_{part}_print_pose.stl")
        parts[part] = b3d.import_step(str(fe / f"{NAME}_{part}_hinge.step"))
    T, tt, gap, ch, rh = geo["thickness_mm"], geo["tongue_mm"], geo["axial_gap_mm"], geo["cheek_mm"], 0.5 * geo["hole_diameter_mm"]
    ret, hw = rc["retention"], clevis_kit.PIVOT_HARDWARE[HARDWARE]

    class _Spec:                                                  # pivot_solids needs the knuckle thickness and a location only
        thickness_mm = T
    joint = {"spec": _Spec, "meta": {"location": b3d.Location()}}
    pivot = clevis_kit.pivot_solids(joint, HARDWARE)
    b3d.export_step(b3d.Compound(children=list(pivot.values())), str(OUT / "step" / f"pivot_{HARDWARE}_nominal_play.step"))
    b3d.export_step(b3d.Compound(children=[parts["catal"], parts["dil"], *pivot.values()]), str(OUT / "step" / f"{NAME}_assembly_open_with_pivot_{HARDWARE}.step"))
    # printed gauge pins and clip of the joint's printed-pin set (fit and folding checks before metal parts exist; no load test)
    spec_pin = type("S", (), {"pin_diameter_mm": geo["pin_diameter_mm"]})
    kit = clevis_kit.pin_hardware(spec_pin)
    gauges = {}
    for k, dia in enumerate(geo["printed_pin_diameters_mm"]):
        gauges[f"gauge_pin_{round(100 * dia):d}"] = pp.pin_solid(dia, T, k, kit)
    gauges["gauge_clip"] = pp.clip_solid(kit)
    for label, shape in gauges.items():
        b3d.export_step(shape, str(OUT / "step" / f"{label}.step"))
        b3d.export_stl(shape, str(OUT / "stl" / f"{label}_print_pose.stl"), tolerance=0.01, angular_tolerance=0.1)

    # ---- drawings, cut from the meshes of the two solids
    mesh = {k: cad.tessellate(v, 0.02, 0.1) for k, v in parts.items()}
    col = {"catal": "#1f4e79", "dil": "#b03a2e"}
    dim = {"T": T, "tongue": tt, "axial_gap": gap, "cheek": ch, "hole_r": rh, "seat_r": ret["seat_radius_mm"], "play": ret["axial_gap_mm"], "play_max": ret["axial_gap_max_mm"],
           "hw": hw}

    def lines(ax, segs, i, j, **kw):
        ax.add_collection(LineCollection(segs[:, :, [i, j]], **kw))

    def extent(segs, i, where=None, tol=0.4):
        s = segs.reshape(-1, 3)
        if where is not None:
            s = s[np.abs(s[:, where[0]] - where[1]) < tol]
        return float(s[:, i].min()), float(s[:, i].max())

    tab_r, fillet, lap = geo["tab_radius_mm"], rc.get("tail_root_fillet_mm", 0.0), geo["lap_radius_mm"]
    # 1) plan: the tongue layer (w = 0) and the cheek just under its seat plane (w = T/2 - 0.03)
    fig, ax = plt.subplots(figsize=(11, 11))
    mid = {k: cut(*mesh[k], 2, 0.0) for k in mesh}
    top = cut(*mesh["catal"], 2, 0.5 * T - 0.03)
    lines(ax, top, 0, 1, colors="#7fa6c9", linewidths=0.7)
    for k in mesh:
        lines(ax, mid[k], 0, 1, colors=col[k], linewidths=1.0)
    th = np.linspace(0, 2 * math.pi, 241)
    for r, style, label in ((0.5 * hw["washer"]["outer_diameter_mm"], "k-", "pul Ø12"), (ret["seat_radius_mm"], "k--", f"yuva halkası Ø{2 * ret['seat_radius_mm']:g}")):
        ax.plot(r * np.cos(th), r * np.sin(th), style, linewidth=0.9, label=label)
    for p in rc["probes"]:
        if p["name"].startswith("tail_root"):
            ax.plot(*p["at_mm"], "o", color="black", markersize=3)
            ax.annotate(f"kuyruk kökü R{fillet:g}", p["at_mm"], (p["at_mm"][0] * 1.9, p["at_mm"][1] - 5.0), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
    ax.annotate(f"delik Ø{2 * rh:g}", (rh * 0.7, rh * 0.7), (11.0, 9.0), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
    ax.annotate(f"dil sekmesi R{tab_r:.2f}", (tab_r * math.cos(math.radians(200)), tab_r * math.sin(math.radians(200))), (-30.0, -3.0), fontsize=8,
                arrowprops={"arrowstyle": "->", "lw": 0.6})
    ax.annotate("stop kuyruğu ve duvarı", (0.0, -lap), (6.0, -lap - 4.0), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
    ax.set_xlim(-lap - 6, lap + 6)
    ax.set_ylim(-lap - 12, lap + 8)
    ax.set_aspect("equal")
    ax.set_xlabel("u, veter (firar kenarına doğru) [mm]")
    ax.set_ylabel("v, açıklık (dışa doğru) [mm]")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title(f"{NAME}: mafsal planı. Lacivert: çatal, w = 0; açık mavi: çatal yanağı, yuva düzleminin 0,03 mm altı; kırmızı: dil, w = 0", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "drawings" / "drawing_1_plan.png", dpi=160)
    plt.close(fig)
    # 2), 3) sections through the pin axis
    measured = {}
    for n, (axis, i, along, name) in enumerate(((1, 0, "u, veter", "chord"), (0, 1, "v, açıklık", "span")), start=2):
        fig, ax = plt.subplots(figsize=(13, 6.2))
        sec = {k: cut(*mesh[k], axis, 0.0) for k in mesh}
        for k in mesh:
            lines(ax, sec[k], i, 2, colors=col[k], linewidths=1.0)
        stack(ax, dim, dim["play"], along=along)
        for sg in (-1, 1):
            ax.plot([-dim["seat_r"], dim["seat_r"]], [sg * 0.5 * T] * 2, color="black", linewidth=0.5, linestyle=":")
        lo, hi = extent(sec["catal"], i)
        ax.set_xlim(max(lo, -lap - 4) - 1, min(hi, lap + 4) + 1)
        ax.set_ylim(-0.5 * T - 6.5, 0.5 * T + 6.5)
        ax.set_aspect("equal")
        ax.annotate(f"T = {T:g}", (dim["seat_r"] + 1.0, 0.5 * T), (dim["seat_r"] + 3.0, 0.5 * T + 3.5), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
        ax.annotate(f"yanak {ch:g} (halka altında)", (-dim["seat_r"] + 0.6, 0.5 * T - 0.5 * ch), (-dim["seat_r"] - 9.0, 0.5 * T + 3.5), fontsize=8,
                    arrowprops={"arrowstyle": "->", "lw": 0.6})
        ax.annotate(f"dil {tt:g}, her yanda aralık {gap:g}", (rh + 2.0, 0.0), (rh + 6.0, -0.5 * T - 4.5), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
        ax.annotate(f"eksenel boşluk {dim['play']:.2f} (en büyük {dim['play_max']:.2f})", (0.5 * hw["washer"]["outer_diameter_mm"] - 0.4, 0.5 * T + 0.5 * dim["play"]),
                    (rh + 6.0, 0.5 * T + 5.0), fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.6})
        ax.set_title(f"{NAME}: pim ekseninden kesit, {along} boyunca (diğer koordinat 0). Çatal lacivert, dil kırmızı, donanım {HARDWARE} gri (anma boşluğunda, "
                     "baş pulu yuvasında)", fontsize=9)
        fig.tight_layout()
        fig.savefig(OUT / "drawings" / f"drawing_{n}_section_{name}.png", dpi=160)
        plt.close(fig)
        # the smallest sections on this cut: material widths at the pin line
        seg_t = sec["dil"].reshape(-1, 3)
        seg_c = sec["catal"].reshape(-1, 3)
        measured[name] = {"tongue_extent_mm": [float(seg_t[:, i].min()), float(seg_t[:, i].max())],
                          "clevis_cheek_extent_mm": [float(seg_c[np.abs(seg_c[:, 2]) > 0.5 * tt + gap + 0.05][:, i].min()),
                                                     float(seg_c[np.abs(seg_c[:, 2]) > 0.5 * tt + gap + 0.05][:, i].max())]}
    schematic(OUT / "drawings" / "drawing_4_stack_schematic.png", dim)
    schematic(HERE / "fig_seat_stack.png", dim)                   # the public figure: numbers only
    c0, c1 = measured["chord"]["tongue_extent_mm"]
    k0, k1 = measured["chord"]["clevis_cheek_extent_mm"]
    doc = {"kind": "pyfoldable.prototype.seat_specimen_package/1", "name": NAME, "status": "design draft: not sliced by the operator, not printed, not measured",
           "physical_qualification": False, "joint_sha256": record["joint_sha256"], "specimen_sha256": record["specimen_sha256"],
           "candidate_sha256": record["candidate_sha256"], "frame": geo["frame"], "stub_mm": record["stub_mm"], "print": geo["print"],
           "print_pose_size_mm": record["print_pose_size_mm"], "volume_mm3": record["volume_mm3"],
           "nominal": {"knuckle_thickness_mm": T, "tongue_mm": tt, "cheek_mm": ch, "axial_gap_each_side_mm": gap, "hole_diameter_mm": 2 * rh,
                       "pin_or_sleeve_diameter_mm": geo["pin_diameter_mm"], "seat_ring_diameter_mm": 2 * ret["seat_radius_mm"], "seat_land": ret["seat_land"],
                       "tail_root_radius_mm": fillet, "tab_radius_mm": tab_r, "lap_radius_mm": lap, "wall_radius_mm": geo["wall_radius_mm"],
                       "stop_lever_mm": geo["stop_lever_mm"], "tab_lever_mm": geo["tab_lever_mm"], "clamp_hole_to_pin_mm": geo["clamp_hole_to_pin_mm"],
                       "tab_hole_mm": geo["tab_hole_mm"], "stack_play_mm": {"nominal": ret["axial_gap_mm"], "largest": ret["axial_gap_max_mm"]}},
           "measured_on_the_solids": {"note": "widths on the section through the pin axis along the chord, from the meshes (0.02 mm tolerance)",
                                      "tongue_width_at_pin_line_mm": c1 - c0, "tongue_net_section_at_pin_line_mm2": (c1 - c0 - 2 * rh) * tt,
                                      "cheek_width_at_pin_line_mm": k1 - k0, "cheek_ligament_toward_trailing_edge_mm": k1 - rh,
                                      "cheek_ligament_toward_leading_edge_mm": -k0 - rh, "tongue_ligament_tab_mm": tab_r - rh},
           "hardware": {"pivot": hw, "model_retention": {k: ret[k] for k in ("head", "clip", "axial_gap_mm", "axial_gap_max_mm", "interface")},
                        "printed_gauges": {"pins_mm": geo["printed_pin_diameters_mm"], "head_diameter_mm": kit.head_diameter_mm, "head_height_mm": kit.head_height_mm,
                                           "clip_outer_diameter_mm": kit.clip_seat_mm + 2.0 * kit.clip_arm_mm,
                                           "use": "fit and folding checks before metal parts exist; no load test is defined for them here"}},
           "sweep_short_specimen": record["sweep"], "source_files": record["files"]}
    (OUT / "package.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    print("package geometry written:", OUT, "| measured", json.dumps({k: round(v, 2) for k, v in doc["measured_on_the_solids"].items() if isinstance(v, float)}))


def verify():
    from pyfoldable.prototype import cad
    b3d = cad._b3d()
    (OUT / "docs").mkdir(exist_ok=True)
    for doc in sorted((HERE / "specimen").glob("*.md")):          # the Turkish start-here guide, operator note and protocol travel with the parts
        shutil.copy2(doc, OUT / "docs" / doc.name)
    reopened = {}
    for f in sorted(OUT.rglob("*.step")):
        try:
            shape = b3d.import_step(str(f))
            solids = shape.solids()
            bb = shape.bounding_box()
            reopened[str(f.relative_to(OUT))] = {"solids": len(solids), "volume_mm3": float(sum(s.volume for s in solids)), "valid": bool(all(s.is_valid for s in solids)),
                                                 "size_mm": [float(bb.size.X), float(bb.size.Y), float(bb.size.Z)]}
        except Exception as exc:                                   # a file that does not reopen is said, not dropped
            reopened[str(f.relative_to(OUT))] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    for f in sorted(OUT.rglob("*.3mf")):
        try:
            with zipfile.ZipFile(f) as z:
                bad, names = z.testzip(), z.namelist()
            reopened[str(f.relative_to(OUT))] = {"archive_test": "ok" if bad is None else bad, "members": len(names),
                                                 "has_model": any(n.endswith(".model") for n in names), "has_gcode": any(n.endswith(".gcode") for n in names)}
        except Exception as exc:
            reopened[str(f.relative_to(OUT))] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    (OUT / "reopen_check.json").write_text(json.dumps(reopened, indent=1) + "\n", encoding="utf-8")
    files = {str(f.relative_to(OUT)): {"sha256": sha(f), "bytes": f.stat().st_size} for f in sorted(OUT.rglob("*")) if f.is_file() and f.name != "MANIFEST.json"}
    pkg = json.loads((OUT / "package.json").read_text(encoding="utf-8"))
    (OUT / "MANIFEST.json").write_text(json.dumps({"kind": "pyfoldable.prototype.seat_specimen_manifest/1", "name": NAME, "joint_sha256": pkg["joint_sha256"],
                                                   "specimen_sha256": pkg["specimen_sha256"], "physical_qualification": False, "files": files}, indent=1) + "\n",
                                       encoding="utf-8")
    # the public record lists what the private package holds: names, sizes and hashes only (the slicer's scratch tools are left out of the list)
    listed = {k: v for k, v in files.items() if not k.startswith("slicer/tools/")}
    (HERE / "specimen" / "package_manifest.json").write_text(json.dumps(
        {"kind": "pyfoldable.prototype.seat_specimen_manifest/1", "name": NAME, "joint_sha256": pkg["joint_sha256"], "specimen_sha256": pkg["specimen_sha256"],
         "physical_qualification": False, "status": pkg["status"], "files": listed,
         "reopened": {"step_files": sum(1 for k in reopened if k.endswith(".step")), "projects": sum(1 for k in reopened if k.endswith(".3mf")),
                      "not_reopened": [k for k, v in reopened.items() if "error" in v or v.get("valid") is False or v.get("solids") == 0
                                       or v.get("archive_test", "ok") != "ok"]}}, indent=1) + "\n", encoding="utf-8")
    broken = [k for k, v in reopened.items() if "error" in v or v.get("valid") is False or v.get("solids") == 0 or v.get("archive_test", "ok") != "ok"]
    print("files", len(files), "| reopened", len(reopened) - len(broken), "of", len(reopened), "| not reopened", broken or "none")


if __name__ == "__main__":
    {"geometry": geometry, "verify": verify}[sys.argv[1] if len(sys.argv) > 1 else "geometry"]()
