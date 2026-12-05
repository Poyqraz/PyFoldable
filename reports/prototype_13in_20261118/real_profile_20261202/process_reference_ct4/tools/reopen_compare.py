"""Compare each delivered project with what the Bambu Studio CLI wrote after loading it again.
Run: called by reopen_check.sh:  python -I tools/reopen_compare.py <package dir> <job root> <out.json>
Compares every key of Metadata/project_settings.config, the placements, the meshes and the G-code.
"""
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import gcode_parse  # noqa: E402
from pr_common import project_objects  # noqa: E402

PKG, JOBS, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3])


placements = project_objects


def gcode(z):
    raw = z.read("Metadata/plate_1.gcode")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "g.gcode"
        p.write_bytes(raw)
        s = gcode_parse.segments(str(p))
    s["len"] = np.hypot(s["x1"] - s["x0"], s["y1"] - s["y0"])
    s["name"] = np.array(s["features"], dtype=object)[s["feat"]]
    return raw, s


def samples(s, L, model_only=False):
    k = np.where((s["layer"] == L) & (~np.isin(s["name"], ("Support", "Support interface", "Support transition")) | (not model_only)))[0]
    if not len(k):
        return np.zeros((1, 2)) + 1e6
    n = np.maximum(1, np.ceil(s["len"][k] / 0.1)).astype(int)
    rep = np.repeat(k, n)
    f = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)
    return np.c_[s["x0"][rep] + f * (s["x1"][rep] - s["x0"][rep]), s["y0"][rep] + f * (s["y1"][rep] - s["y0"][rep])]


def gcode_compare(za, zb):
    ra, a = gcode(za)
    rb, b = gcode(zb)
    code = lambda r: [x for x in r.decode("utf-8", "replace").splitlines() if x and not x.startswith(";")]   # noqa: E731
    ca, cb = code(ra), code(rb)
    out = {"byte_identical": ra == rb, "identical_after_dropping_comment_lines": ca == cb,
           "non_comment_lines": [len(ca), len(cb)],
           "non_comment_lines_same_multiset": sorted(ca) == sorted(cb),
           "layers": [int(a["layer"].max()) + 1, int(b["layer"].max()) + 1],
           "header": {k: [a["header"].get(k), b["header"].get(k)] for k in (
               "total layer number", "total filament length [mm]", "total filament weight [g]", "model printing time", "max_z_height")},
           "per_feature": {}}
    for f in sorted(set(a["features"]) | set(b["features"])):
        ea, eb = float(a["e"][a["name"] == f].sum()), float(b["e"][b["name"] == f].sum())
        la, lb = float(a["len"][a["name"] == f].sum()), float(b["len"][b["name"] == f].sum())
        out["per_feature"][f] = {"filament_mm": [round(ea, 3), round(eb, 3)], "path_mm": [round(la, 2), round(lb, 2)],
                                 "filament_rel_diff": round(abs(ea - eb) / max(ea, eb, 1e-9), 5)}
    out["max_filament_rel_diff_over_features"] = max(v["filament_rel_diff"] for v in out["per_feature"].values())
    ea = np.bincount(a["layer"], a["e"], minlength=out["layers"][0])
    eb = np.bincount(b["layer"], b["e"], minlength=out["layers"][1])
    if len(ea) == len(eb):
        out["max_abs_filament_diff_in_one_layer_mm"] = round(float(np.abs(ea - eb).max()), 4)
        for key, model_only in (("toolpath_distance_mm", False), ("toolpath_distance_model_beads_only_mm", True)):
            d = []
            for L in range(len(ea)):
                pa, pb = samples(a, L, model_only), samples(b, L, model_only)
                d.append(np.r_[cKDTree(pa).query(pb)[0], cKDTree(pb).query(pa)[0]])
            d = np.concatenate(d)
            out[key] = {
                "method": "every extruding move sampled each 0.1 mm; distance to the nearest sample of the other file in the same layer, both ways "
                          "(identical paths give at most about 0.07 from the sampling itself)",
                "median": round(float(np.median(d)), 4), "p99": round(float(np.percentile(d, 99)), 4), "max": round(float(d.max()), 4),
                "fraction_above_0.2": round(float((d > 0.2).mean()), 6), "samples": int(len(d))}
    return out


def compare(plate, mode):
    d = JOBS / f"reopen_{plate}_{mode}"
    delivered = PKG / f"CT4_{plate}_process_reference.3mf"
    res = json.loads((d / "result.json").read_text()) if (d / "result.json").exists() else {}
    out = {"command_line": (d / "cmdline.txt").read_text().strip(), "process_exit_code": int((d / "exit_code.txt").read_text()),
           "cli_return_code": res.get("return_code"), "cli_error_string": res.get("error_string"),
           "reopened_project_written": (d / "reopened.3mf").exists()}
    if not out["reopened_project_written"]:
        return out
    za, zb = zipfile.ZipFile(delivered), zipfile.ZipFile(d / "reopened.3mf")
    out["reopened_sha256"] = hashlib.sha256((d / "reopened.3mf").read_bytes()).hexdigest()
    out["zip_members"] = {"only_in_delivered": sorted(set(za.namelist()) - set(zb.namelist())),
                          "only_in_reopened": sorted(set(zb.namelist()) - set(za.namelist()))}
    sa, sb = (json.loads(z.read("Metadata/project_settings.config")) for z in (za, zb))
    diff = {k: {"delivered": sa.get(k, "<absent>"), "reopened": sb.get(k, "<absent>")} for k in sorted(set(sa) | set(sb)) if sa.get(k) != sb.get(k)}
    out["project_settings"] = {"keys_delivered": len(sa), "keys_reopened": len(sb), "differing_keys": diff, "differing_key_count": len(diff)}
    pa, pb = placements(za), placements(zb)
    out["placements"] = {"object_names_same_set": sorted(pa) == sorted(pb), "object_order_same": list(pa) == list(pb), "objects": {}}
    for n in pa:
        a, b = pa[n], pb.get(n)
        if b is None:
            out["placements"]["objects"][n] = "missing in the reopened project"
            continue
        same = a["vertices_bed"].shape == b["vertices_bed"].shape
        out["placements"]["objects"][n] = {
            "composed_mesh_to_bed_transform_delivered_rows": np.round(a["composed"][:, :3], 7).tolist(),
            "composed_transform_max_abs_difference": float(np.abs(a["composed"] - b["composed"]).max()),
            "stored_as": {"delivered": {k: a[k] for k in ("component", "build_item")}, "reopened": {k: b[k] for k in ("component", "build_item")}},
            "model_settings_part_matrix_equal": a["part_matrix"] == b["part_matrix"],
            "vertices": [len(a["vertices_bed"]), len(b["vertices_bed"])], "triangles": [a["triangles"], b["triangles"]],
            "max_abs_vertex_difference_in_bed_coordinates_mm": float(np.abs(a["vertices_bed"] - b["vertices_bed"]).max()) if same else None}
    o = [v for v in out["placements"]["objects"].values() if isinstance(v, dict)]
    out["placements"]["max_composed_transform_difference"] = max(v["composed_transform_max_abs_difference"] for v in o)
    out["placements"]["max_vertex_difference_in_bed_coordinates_mm"] = max(v["max_abs_vertex_difference_in_bed_coordinates_mm"] or 0 for v in o)
    if "Metadata/plate_1.gcode" in zb.namelist():
        out["gcode"] = gcode_compare(za, zb)
        pl = res["sliced_plates"][0]
        ref = json.loads((PKG / "settings" / f"{plate}_slicer_result.json").read_text())["sliced_plates"][0]
        out["slicer_result"] = {k: [ref.get(k), pl.get(k)] for k in ("total_predication", "main_predication", "warning_message")}
        out["slicer_result"]["filament_g"] = [ref["filaments"][0]["total_used_g"], pl["filaments"][0]["total_used_g"]]
        out["slicer_result"]["sliced_time_ms"] = pl.get("times", {}).get("sliced_time")
    else:
        out["gcode"] = "the export-only run writes no G-code (expected: nothing was sliced)"
    return out


def run_to_run(plate):
    a, b = (JOBS / f"reopen_{plate}_{m}" / "reopened.3mf" for m in ("reslice", "reslice_again"))
    if not (a.exists() and b.exists()):
        return None
    g = gcode_compare(zipfile.ZipFile(a), zipfile.ZipFile(b))
    return {k: g[k] for k in ("byte_identical", "identical_after_dropping_comment_lines", "non_comment_lines_same_multiset",
                              "max_filament_rel_diff_over_features", "toolpath_distance_mm", "toolpath_distance_model_beads_only_mm") if k in g}


out = {"what": "each delivered project loaded alone by the Bambu Studio 02.09.02.62 CLI into a clean output directory; "
               "'delivered' = file in this folder, 'reopened' = what the CLI wrote",
       "delivered": {}, "plates": {}}
for plate in ("01B", "01A"):
    p = PKG / f"CT4_{plate}_process_reference.3mf"
    z = zipfile.ZipFile(p)
    out["delivered"][p.name] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                                "gcode_md5_member_matches": hashlib.md5(z.read("Metadata/plate_1.gcode")).hexdigest().lower()
                                == z.read("Metadata/plate_1.gcode.md5").decode().strip().lower()}
    out["plates"][plate] = {m: compare(plate, m) for m in ("reslice", "reslice_again", "export_only")}
    out["plates"][plate]["reslice_vs_reslice_again"] = run_to_run(plate)
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
for plate, v in out["plates"].items():
    for m in ("reslice", "reslice_again", "export_only"):
        r = v[m]
        print(plate, m, "rc", r["cli_return_code"], "settings diff", r.get("project_settings", {}).get("differing_key_count"),
              "placement", {k: v2 for k, v2 in r["placements"].items() if k != "objects"} if "placements" in r else None)
        if isinstance(r.get("gcode"), dict):
            g = r["gcode"]
            print("   gcode identical(no comments):", g["identical_after_dropping_comment_lines"], "same multiset:", g["non_comment_lines_same_multiset"],
                  "max feature rel diff", g["max_filament_rel_diff_over_features"],
                  {k: v2 for k, v2 in g.get("toolpath_distance_mm", {}).items() if k != "method"}, g["header"], r["slicer_result"])
    rr = v["reslice_vs_reslice_again"]
    print(plate, "run to run:", {k: (v2 if k != "toolpath_distance_mm" else {a: b for a, b in v2.items() if a != "method"}) for k, v2 in rr.items()})
