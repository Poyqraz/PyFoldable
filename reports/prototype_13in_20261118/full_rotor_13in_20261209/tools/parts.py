"""The hub and the print export of a key of this record (``r13.py hub KEY``, ``r13.py export KEY``).

hub: S95R's root attachment and split hub (``fold_dynamics_20261205/tools/hub.py``: a collared round shank on each inner blade,
clamped in a hub split on the plane through both shank axes) on this rotor. Only dimensions change: the sizes that fit the blade's
root are S95R's scaled with the rotor (the root region is the same r/R of the same source blade at half the radius); the socket
fit stays absolute (a manufacturing clearance); the clamp bolts become M3 (hardware sized on its own) at the first turn of the
pattern, in 5 deg steps, where each hole with half a millimetre of wall passes clear of both roots. The motor interface is left
UNRESOLVED: no shaft bore and no motor bolt pattern are drawn (the motor is not known; nothing is invented for it).

export: every full printed part as STEP and as a closed binary STL in millimetres (``cad.write_closed_stl``: a mesh that is not
closed is refused, never repaired), the STL read back and counted again, a manifest with hashes, volumes, boxes and mesh reports
(private: boxes are part extents). Also measured on the solids: the deployed rotor's swept tip radius and tip-to-tip size, mass
and inertia of each printed part and of the rotor (design mass model), the steel pivot.
"""
import hashlib
import importlib.util
import json
import math
import shutil
from pathlib import Path

import numpy as np

import r13
from r13 import HERE, PRIVATE, alt  # noqa: F401
from pyfoldable.prototype import cad, clevis, clevis_kit, mass
from pyfoldable.prototype.design import MATERIALS

_src = importlib.util.spec_from_file_location("s95r_hub", r13.P13 / "fold_dynamics_20261205/tools/hub.py")
S95R_HUB = importlib.util.module_from_spec(_src)
_src.loader.exec_module(S95R_HUB)
S95R_TIP_MM = 330.2                                    # S95R's tip radius (660.4 mm rotor): first-party target sizes, not source data
CLAMP_M3 = {"bolt": "M3", "count": 4, "hole_mm": 3.4, "note": "ISO 273 medium clearance hole for M3 (standard table value, not read on a source here)"}
WALL_MM = 0.5                                          # wall asked around a clamp hole where it passes the roots (as S95R's scan)


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sizes(d) -> dict:
    k = 165.1 / S95R_TIP_MM                            # the two rotors' target radii (first-party): 0.5
    h = S95R_HUB
    return {"scale_to_s95r": k, "SHANK_D": h.SHANK_D * k, "COLLAR_D": h.COLLAR_D * k, "COLLAR_L": h.COLLAR_L * k, "R_IN": h.R_IN * k,
            "R_SOCKET": h.R_SOCKET * k, "R_SPAR": h.R_SPAR * k, "SPAR_TIP_D": h.SPAR_TIP_D * k, "FLAT": h.FLAT * k, "FIT": h.FIT,
            "HUB_D": h.HUB_D * k, "HUB_H": h.HUB_H * k, "CLAMP_CIRCLE": h.CLAMP["circle_mm"] * k}


def union_checked(body, adds, what):
    """``body`` with ``adds`` as one valid solid of the volume the parts give (their own union's volume less what lies inside
    ``body``): the kernel has returned the body alone from this union, with no error (R13's root, 2026-12-10). Other operand
    orders are tried; a union that never reaches the volume is a failure, never a part."""
    add = clevis._bool("+", *adds) if len(adds) > 1 else adds[0]
    want = clevis.volume(body) + clevis.volume(add) - clevis.volume(clevis._bool("&", add, body))
    got = []
    for how, make in (("fuse", lambda: clevis._bool("+", body, add)), ("fuse, operands swapped", lambda: clevis._bool("+", add, body)),
                      ("fuse, one part at a time", lambda: clevis._bool("+", body, *adds)),
                      ("fuse with a fuzzy value of 1e-4 mm", lambda: fuzzy_fuse(body, add, 1e-4)),
                      ("the parts cut out of the body, then fused to it", lambda: clevis._bool("+", clevis._bool("-", body, add), add)),
                      ("the parts cut out of the body, then glued to it", lambda: fuzzy_fuse(clevis._bool("-", body, add), add, 0.0, glue=True))):
        try:
            out = clevis._solid(make(), what)
        except (clevis.KernelFailure, RuntimeError) as exc:
            got.append(f"{how}: {str(exc)[:90]}")
            continue
        if abs(clevis.volume(out) - want) <= clevis.UNION_TOL_MM3:
            UNIONS[what] = {"how": how, "volume_mm3": clevis.volume(out), "expected_mm3": want, "refused_before": got}
            return out
        got.append(f"{how}: {clevis.volume(out):.2f} mm3")
    raise SystemExit(f"{what}: no union reached {want:.2f} mm3 ({got})")


UNIONS = {}


def fuzzy_fuse(a, b, fuzz, glue=False):
    """The kernel's fuse with a fuzzy value (faces within ``fuzz`` of each other are treated as one; no shape is moved), or with the
    glue option for two bodies that share faces and no volume."""
    from OCP.BOPAlgo import BOPAlgo_GlueEnum
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.TopTools import TopTools_ListOfShape
    op, la, lb = BRepAlgoAPI_Fuse(), TopTools_ListOfShape(), TopTools_ListOfShape()
    la.Append(clevis._w(a))
    lb.Append(clevis._w(b))
    op.SetArguments(la)
    op.SetTools(lb)
    if fuzz:
        op.SetFuzzyValue(fuzz)
    if glue:
        op.SetGlue(BOPAlgo_GlueEnum.BOPAlgo_GlueShift)
    op.Build()
    if not op.IsDone() or op.Shape().IsNull():
        raise clevis.KernelFailure("fuzzy fuse did not complete")
    return op.Shape()


def hub(key: str):
    b3d = cad._b3d()
    c = r13.context(key)
    d, out = c["d"], c["out"]
    z = sizes(d)
    rec = json.loads((out / "alternative_full.json").read_text(encoding="utf-8"))
    inner = b3d.import_step(str(out / "step" / "ic_kanat.step")).solids()[0]
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    r0 = z["R_SOCKET"] + 2.0 * z["scale_to_s95r"]
    rc = clevis._root_chord(d)
    sec = cad.section_points(d, r0, chord_mm=rc(r0))
    xc, zc = float(0.5 * (sec[:, 0].min() + sec[:, 0].max())), float(0.5 * (sec[:, 2].min() + sec[:, 2].max()))
    along_y = lambda body, y0: b3d.Pos(xc, y0, zc) * (b3d.Rot(-90.0, 0.0, 0.0) * body)       # noqa: E731
    shank = along_y(b3d.Solid.make_cylinder(0.5 * z["SHANK_D"], z["R_SOCKET"] - z["R_IN"]), z["R_IN"])
    spar = along_y(b3d.Solid.make_cone(0.5 * z["SHANK_D"], 0.5 * z["SPAR_TIP_D"], z["R_SPAR"] - z["R_SOCKET"]), z["R_SOCKET"])
    collar = along_y(b3d.Solid.make_cylinder(0.5 * z["COLLAR_D"], z["COLLAR_L"]), z["R_IN"])
    flat_cut = b3d.Pos(xc, z["R_IN"] + 0.5 * z["COLLAR_L"], zc + 0.5 * z["COLLAR_D"] - 0.5 * z["FLAT"]) * b3d.Box(z["COLLAR_D"] + 2.0, z["COLLAR_L"] + 0.02, z["FLAT"])
    collar = clevis._bool("-", collar, flat_cut)
    # the kernel misreads the spar against the whole inner blade (R13: its common volume came back as all of the spar or none, and
    # every union as two bodies), and reads it correctly against the root's own piece. So the root piece is split off by a plane
    # outboard of the spar, joined to the shank, spar and collar, and joined back; each union is checked against its volume
    cut_y = z["R_SPAR"] + 5.0
    keep = b3d.Pos(0.0, cut_y - 100.0, 0.0) * b3d.Box(400.0, 200.0, 400.0)
    near, rest = clevis._solid(clevis._bool("&", inner, keep), "root piece"), clevis._solid(clevis._bool("-", inner, keep), "blade outboard of the root piece")
    root_piece = union_checked(near, (shank, spar, collar), "root piece with its shank, spar and collar")
    root = union_checked(root_piece, (rest,), "inner blade with its root shank")
    disc = b3d.Pos(0.0, 0.0, zc - 0.5 * z["HUB_H"]) * b3d.Solid.make_cylinder(0.5 * z["HUB_D"], z["HUB_H"])
    fit = z["FIT"]
    socket1 = clevis._bool("+", along_y(b3d.Solid.make_cylinder(0.5 * z["SHANK_D"] + fit, 0.5 * z["HUB_D"]), z["R_IN"] - fit),
                           along_y(b3d.Solid.make_cylinder(0.5 * z["COLLAR_D"] + fit, z["COLLAR_L"] + 2.0 * fit), z["R_IN"] - fit))
    flat_fill = b3d.Pos(xc, z["R_IN"] + 0.5 * z["COLLAR_L"], zc + 0.5 * z["COLLAR_D"] - 0.5 * z["FLAT"] + fit) * b3d.Box(z["COLLAR_D"] + 2.0, z["COLLAR_L"] + 2.0 * fit, z["FLAT"])
    socket1 = clevis._bool("-", socket1, flat_fill)
    body = clevis._bool("-", disc, socket1, turn(b3d.Compound(socket1)))
    body = clevis._bool("-", body, near, turn(near))          # the hub (radius well inside cut_y) meets the root piece only

    def holes(a0, grow=0.0):
        return [b3d.Pos(0.5 * z["CLAMP_CIRCLE"] * math.cos(math.radians(a0 + 90.0 * k)), 0.5 * z["CLAMP_CIRCLE"] * math.sin(math.radians(a0 + 90.0 * k)), zc - z["HUB_H"])
                * b3d.Solid.make_cylinder(0.5 * CLAMP_M3["hole_mm"] + grow, 2.0 * z["HUB_H"]) for k in range(CLAMP_M3["count"])]
    scan = {}
    for a0 in range(0, 90, 5):
        scan[a0] = sum(clevis.volume(clevis._bool("&", h, root_piece)) + clevis.volume(clevis._bool("&", h, turn(root_piece))) for h in holes(a0, WALL_MM))
    clear = [a for a, v in scan.items() if v <= 1e-6]
    angle = clear[0] if clear else None
    if angle is None:
        raise SystemExit(f"{key}: no turn of the M3 clamp pattern passes clear of the roots with {WALL_MM} mm of wall: {scan}")
    rim_wall = 0.5 * z["HUB_D"] - 0.5 * z["CLAMP_CIRCLE"] - 0.5 * CLAMP_M3["hole_mm"]
    body = clevis._bool("-", body, *holes(angle))
    low = clevis._bool("&", body, b3d.Pos(0.0, 0.0, zc - 0.5 * z["HUB_H"]) * b3d.Box(2 * z["HUB_D"], 2 * z["HUB_D"], z["HUB_H"]))
    upp = clevis._bool("&", body, b3d.Pos(0.0, 0.0, zc + 0.5 * z["HUB_H"]) * b3d.Box(2 * z["HUB_D"], 2 * z["HUB_D"], z["HUB_H"]))
    low, upp = clevis._solid(low, "hub lower half"), clevis._solid(upp, "hub upper half")
    parts = {"ic_kanat_kok": root, "gobek_alt": low, "gobek_ust": upp}
    files = {}
    for name, shape in parts.items():
        path = out / "step" / f"{name}.step"
        b3d.export_step(shape, str(path))
        files[path.name] = {"sha256": sha(path), "bytes": path.stat().st_size, "volume_mm3": clevis.volume(shape), "solids": len(shape.solids())}
    # read on the root pieces (the whole blade misled the kernel); each overlap by two operations, as ``clevis.contact`` does
    overlap = {"root shank and blade 1 against the hub": clevis.contact(root_piece, body),
               "blade 2 against the hub": clevis.contact(turn(root_piece), body),
               "the two root shanks against each other": clevis.contact(root_piece, turn(root_piece))}
    if any(v is None or v > clevis.OVERLAP_MM3 for v in overlap.values()):
        raise SystemExit(f"{key}: hub and roots overlap or the check is unresolved: {overlap}")
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    m_root = mass.printed(root, d)
    blade_g = m_root.mass_g + rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]
    cg_r = (m_root.mass_g * math.hypot(m_root.cg_mm[0], m_root.cg_mm[1]) + (rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]) * rec["placement"]["pin_point_P"][1]) / blade_g
    shoulder = math.pi / 4.0 * (z["COLLAR_D"] ** 2 - z["SHANK_D"] ** 2) - z["FLAT"] * z["COLLAR_D"] * 0.6
    a_shank = math.pi / 4.0 * z["SHANK_D"] ** 2
    checks = {}
    for rpm in r13.SPEEDS_RPM:
        om = rpm * 2.0 * math.pi / 60.0
        cf = blade_g / 1000.0 * om * om * cg_r / 1000.0
        checks[f"{rpm:.0f} rpm, exploratory"] = {"rpm": rpm, "blade_mass_g": blade_g, "centrifugal_force_n": cf, "collar_shoulder_bearing_mpa": cf / shoulder,
                                                 "shank_tension_mpa": cf / a_shank, "utilisation_in_plane_with_safety_factor": sf * cf / a_shank / mat["tensile_xy_mpa"],
                                                 "utilisation_across_layers_with_safety_factor": sf * cf / a_shank / mat["tensile_z_mpa"],
                                                 "bending": "not included: no aerodynamic load at these exploratory speeds (centrifugal only)"}
    doc = {"schema": "pyfoldable.prototype.hub_root/1", "physical_qualification": False, "key": key, "design": rec["name"],
           "layout": "S95R's: collared round root shank on each inner blade, clamped in a hub split on the plane through both shank axes",
           "changes_from_s95r": {"blade_interface_sizes": "S95R's scaled with the rotor (shank, collar, flat, spar, socket radii, hub disc)",
                                 "socket_clearance_on_radius_mm": fit, "clamp": f"{CLAMP_M3['count']} x {CLAMP_M3['bolt']} (S95R: 4 x M4), pattern turned to {angle} deg",
                                 "motor": "removed: UNRESOLVED interface (no shaft bore and no bolt pattern drawn; the motor is not known)"},
           "shank": {"diameter_mm": z["SHANK_D"], "collar_diameter_mm": z["COLLAR_D"], "collar_length_mm": z["COLLAR_L"], "flat_depth_mm": z["FLAT"],
                     "spar_tip_diameter_mm": z["SPAR_TIP_D"]},
           "hub": {"diameter_mm": z["HUB_D"], "height_mm": z["HUB_H"], "split": "on the plane through the two shank axes", "socket_clearance_on_radius_mm": fit,
                   "clamp": {**CLAMP_M3, "circle_mm": z["CLAMP_CIRCLE"], "angle_deg": angle, "wall_to_the_rim_mm": rim_wall,
                             "scan_wall_mm": WALL_MM, "turns_clear_of_the_roots_deg": clear}},
           "motor_interface": {"status": "UNRESOLVED: no shaft bore, no bolt pattern, no shaft fit; to be drawn when the motor is known"},
           "files": files, "mass_g": {"inner_blade_with_root": m_root.mass_g, "inner_blade_before": rec["mass"]["inner_g"],
                                      "hub_lower": mass.printed(low, d).mass_g, "hub_upper": mass.printed(upp, d).mass_g},
           "overlap_mm3": overlap, "root_union": {k: {a: b for a, b in v.items() if a != "volume_mm3" and a != "expected_mm3"} | {
               "volume_error_mm3": v["volume_mm3"] - v["expected_mm3"]} for k, v in UNIONS.items()},
           "hand_checks": checks, "safety_factor": sf,
           "limits": ["hand values on plain sections, centrifugal only, at exploratory speeds (no operating point)", "no stress concentration at the collar",
                      "the socket fit and the bolts' preload are not assessed; nothing is printed", "the motor interface is not designed"]}
    (HERE / f"hub_{key}.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    (out / "hub_private.json").write_text(json.dumps({"shank_axis_x_mm": xc, "shank_axis_z_mm": zc, "clamp_scan_mm3": scan}, indent=1) + "\n", encoding="utf-8")
    print(key, "root", round(m_root.mass_g, 2), "g | hub halves", round(doc["mass_g"]["hub_lower"], 2), round(doc["mass_g"]["hub_upper"], 2), "| overlap",
          {k: round(v, 4) for k, v in overlap.items()}, "| clamp at", angle, "clear turns", clear, "| rim wall", round(rim_wall, 2), flush=True)


def publish(key: str):
    """``print_<KEY>.json`` here from the private print manifest: identities, mesh counts and verdicts, the deployed size against the
    target, masses and the rotor's inertia. Boxes, volumes and places stay in the manifest (part extents)."""
    m = json.loads((PRIVATE / key / "print" / "manifest.json").read_text(encoding="utf-8"))
    counts = ("closed", "triangles", "boundary_edges", "nonmanifold_edges", "orientation_conflicts", "degenerate_triangles", "components")
    parts = {n: {"what": p["what"], "quantity_per_rotor": p["quantity_per_rotor"], "step_sha256": p["step_sha256"], "stl_sha256": p.get("stl_sha256"),
                 "refused": p.get("refused"), "faces": p["faces"], "untriangulated_faces_on_a_plain_mesh": p["untriangulated_faces_on_a_plain_mesh"],
                 "mesh": {k: p["mesh_report"][k] for k in counts} if "mesh_report" in p else None,
                 "mesh_volume_over_solid": None if "mesh_report" not in p else round(p["mesh_report"]["volume_ratio_to_solid"], 4),
                 "read_back_closed": (p.get("read_back") or {}).get("closed")} for n, p in m["parts"].items()}
    s, ms = m["deployed_size"], m["mass"]
    doc = {"schema": "pyfoldable.prototype.print_parts_public/1", "physical_qualification": False, "key": key, "design": m["design"], "joint_sha256": m["joint_sha256"],
           "units": "mm", "scale": "100 %", "second_blade": m["second_blade"], "stl_route": "cad.write_closed_stl (tol 0.01 mm, angular 0.1): refuses a mesh that is not closed",
           "parts": parts,
           "deployed_size": {"tip_radius_mm": round(s["tip_radius_mm"], 3), "tip_to_tip_mm": round(s["tip_to_tip_mm"], 3), "target_diameter_mm": s["target_diameter_mm"],
                             "method": s["method"]},
           "tip_trim": None if "tip_trim" not in m else {"circle_radius_mm": m["tip_trim"]["circle_radius_mm"], "removed_mm3": round(m["tip_trim"]["removed_mm3"], 3),
                                                         "what": m["tip_trim"]["what"]},
           "mass_g": {k: round(v, 2) for k, v in ms["parts_g"].items()} | {"pivot_steel_per_blade": round(sum(ms["pivot_g"].values()), 2), "blade": round(ms["blade_g"], 2),
                                                                           "rotor": round(ms["rotor_g"], 2)},
           "rotor_inertia_about_axis_kg_m2": ms["rotor_inertia_about_axis_kg_m2"], "mass_method": ms["method"], "asa": ms["asa"], "mass_note": ms["note"],
           "not_checked": ["slicing, supports, orientation (other agents)", "a print, a measurement, a weighing", "the motor interface (unresolved, not drawn)"]}
    (HERE / f"print_{key}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")
    print("written", HERE / f"print_{key}.json")


def untriangulated(shape):
    """Faces a plain mesh at the export tolerance leaves without triangles (the silent missing-face defect): the count, or the
    mesher's error. ``write_closed_stl`` then re-meshes; this number says whether it had to."""
    from OCP.BRepTools import BRepTools
    BRepTools.Clean_s(shape.wrapped)
    try:
        shape.tessellate(0.01, 0.1)
    except AttributeError as exc:
        return f"mesher error: {exc}"
    n = len(cad.untriangulated_faces(shape))
    BRepTools.Clean_s(shape.wrapped)
    return n


def _frame_location(d, spec):
    b3d = cad._b3d()
    fr = clevis.frame(d, spec)
    return {"spec": spec, "meta": {"location": b3d.Plane(origin=tuple(fr["P"]), x_dir=tuple(fr["e1"]), z_dir=tuple(fr["n"])).location}}


def export(key: str):
    b3d = cad._b3d()
    c = r13.context(key)
    d, spec, out = c["d"], c["spec"], c["out"]
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    pr = out / "print"
    pr.mkdir(parents=True, exist_ok=True)
    plan = {"ic_kanat_kok": ("inner blade with root shank (clevis)", 2), "dis_kanat": ("outer blade (tongue)", 2),
            "gobek_alt": ("hub, lower half", 1), "gobek_ust": ("hub, upper half", 1)}
    shapes, manifest = {}, {"schema": "pyfoldable.prototype.print_parts/1", "physical_qualification": False, "key": key, "design": spec.name,
                            "joint_sha256": clevis.identity(d, spec), "units": "mm", "scale": "100 %",
                            "second_blade": "the same two blade parts turned 180 deg about the rotor axis (not mirrored)", "parts": {}}
    trim = r13.KEYS.get(key, {}).get("trim_tip_mm")
    for name, (what, qty) in plan.items():
        src = out / "step" / f"{name}.step"
        solids = b3d.import_step(str(src)).solids()
        if len(solids) != 1:
            raise SystemExit(f"{name}: {len(solids)} solids in its STEP")
        shape = shapes[name] = solids[0]
        step = pr / f"{name}.step"
        if trim and name == "dis_kanat":
            # the tip's farthest point lies beyond the station plane (its chord is off the span axis): kept inside the target circle
            before = clevis.volume(shape)
            cut = clevis._solid(clevis._bool("&", shape, cad._zcyl(b3d, 0.0, 0.0, -200.0, 200.0, trim)), "outer blade trimmed to the target circle")
            shape = shapes[name] = cut
            b3d.export_step(shape, str(step))
            manifest["tip_trim"] = {"part": name, "circle_radius_mm": trim, "removed_mm3": before - clevis.volume(shape), "generator_step_sha256": sha(src),
                                    "what": "the generator's outer blade intersected with a cylinder of the target radius about the rotor axis: only the tip's end, "
                                            "where the end section's chord lies off the span axis, is beyond it"}
        else:
            shutil.copyfile(src, step)
        stl = pr / f"{name}.stl"
        row = {"what": what, "quantity_per_rotor": qty, "step": step.name, "step_sha256": sha(step), "volume_mm3": clevis.volume(shape)}
        bb = shape.bounding_box()
        row["bounds_mm"] = [[bb.min.X, bb.min.Y, bb.min.Z], [bb.max.X, bb.max.Y, bb.max.Z]]
        row["faces"] = len(shape.faces())
        row["untriangulated_faces_on_a_plain_mesh"] = untriangulated(shape)
        try:
            rep = cad.write_closed_stl(shape, stl)
        except RuntimeError as exc:                                   # refused: reported with its counts, never repaired
            row["stl"] = None
            row["refused"] = str(exc)
            manifest["parts"][name] = row
            print(name, "REFUSED", exc, flush=True)
            continue
        v, f = cad.read_stl(stl)
        back = cad.mesh_report(v, f)
        row.update(stl=stl.name, stl_sha256=sha(stl), mesh_report=rep, read_back=back,
                   read_back_bounds_mm=[np.asarray(v).min(axis=0).tolist(), np.asarray(v).max(axis=0).tolist()])
        manifest["parts"][name] = row
        print(name, {k: rep[k] for k in ("closed", "triangles", "boundary_edges", "nonmanifold_edges", "orientation_conflicts", "degenerate_triangles", "components",
                                         "volume_ratio_to_solid")}, "| read back closed", back["closed"], flush=True)
    # ---- the deployed rotor's size, measured on the solids: farthest point of each part from the rotor axis (fine mesh vertices)
    radius = {}
    for name in ("ic_kanat_kok", "dis_kanat"):
        v, _ = cad.tessellate(shapes[name], 0.005, 0.05)
        radius[name] = float(np.hypot(v[:, 0], v[:, 1]).max())
    tip = max(radius.values())
    manifest["deployed_size"] = {"farthest_point_from_the_axis_mm": radius, "tip_radius_mm": tip, "tip_to_tip_mm": 2.0 * tip,
                                 "target_radius_mm": d.planform.tip_radius_mm, "target_diameter_mm": d.planform.diameter_mm,
                                 "method": "vertices of a 0.005 mm mesh of the deployed solids; the second blade is the first turned 180 deg, so tip to tip is twice "
                                           "the farthest radius (same height)"}
    # ---- mass and inertia (design mass model of the print rule; the pivot as steel on its drawn envelopes)
    pivot = clevis_kit.pivot_solids(_frame_location(d, spec), r13.PIVOT)
    printed = {k: mass.printed(s, d) for k, s in shapes.items()}
    steel = {k: mass.steel(s) for k, s in pivot.items()}
    blade = mass.combine([printed["ic_kanat_kok"], printed["dis_kanat"], *steel.values()])
    other = mass.combine([mass.printed(turn(shapes["ic_kanat_kok"]), d), mass.printed(turn(shapes["dis_kanat"]), d)] + [mass.steel(turn(s)) for s in pivot.values()])
    rotor = mass.combine([blade, other, printed["gobek_alt"], printed["gobek_ust"]])
    z = np.array([0.0, 0.0, 1.0])
    manifest["mass"] = {
        "parts_g": {k: p.mass_g for k, p in printed.items()}, "pivot_g": {k: p.mass_g for k, p in steel.items()},
        "part_inertia_about_rotor_axis_g_mm2": {k: float(z @ p.inertia_about((0.0, 0.0, 0.0)) @ z) for k, p in printed.items()},
        "part_cg_mm": {k: list(p.cg_mm) for k, p in printed.items()},
        "blade_g": blade.mass_g, "rotor_g": rotor.mass_g, "rotor_cg_mm": list(rotor.cg_mm),
        "rotor_inertia_about_axis_kg_m2": float(z @ rotor.inertia_about((0.0, 0.0, 0.0)) @ z) * 1e-9,
        "method": printed["dis_kanat"].method,
        "asa": "the model's material is " + d.print_model.material + "; for ASA scale the printed masses and inertias by the filament's density over "
               f"{MATERIALS[d.print_model.material]['density_g_cm3']} g/cm3 (the owner's ASA grade and its density are not known)",
        "note": "design estimates, nothing weighed; the two halves are one blade turned 180 deg, so their imbalance is zero by construction"}
    (pr / "manifest.json").write_text(json.dumps(manifest, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(key, "tip radius", round(tip, 3), "tip to tip", round(2 * tip, 3), "| rotor", round(rotor.mass_g, 2), "g, I_z",
          manifest["mass"]["rotor_inertia_about_axis_kg_m2"], "| parts", {k: round(p.mass_g, 2) for k, p in printed.items()}, flush=True)
