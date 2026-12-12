"""Manifest of the CT4 process-reference package -> manifest.json. Run LAST (it hashes every other file):
  ./venv/bin/python -I <package>/tools/build_manifest.py [user,names,to,scan,for]
Also records: geometry of the projects against the issued files, a scan of every file and zip member for local
paths or user names, the settings identity of each project and the command lines.
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import pr_common as pc  # noqa: E402
from mesh_probe import read_stl  # noqa: E402
from scan_local_paths import GENERIC_TEXT, scan_files  # noqa: E402

PKG, ROOT = pc.PKG, pc.cc.ROOT
KEYS = ("printer_settings_id", "print_settings_id", "filament_settings_id", "inherits_group", "different_settings_to_system", "curr_bed_type",
        "nozzle_diameter", "layer_height", "initial_layer_print_height", "wall_loops", "wall_generator", "detect_thin_wall",
        "sparse_infill_density", "sparse_infill_pattern", "brim_type", "brim_width", "brim_object_gap", "enable_support", "support_type",
        "support_style", "support_on_build_plate_only", "support_threshold_angle", "support_top_z_distance", "support_bottom_z_distance",
        "support_interface_top_layers", "support_interface_spacing", "support_object_xy_distance", "xy_hole_compensation",
        "xy_contour_compensation", "elefant_foot_compensation", "ironing_type", "line_width", "outer_wall_line_width", "inner_wall_line_width",
        "enable_arc_fitting", "nozzle_temperature", "nozzle_temperature_initial_layer", "cool_plate_temp", "filament_type", "filament_density",
        "filament_flow_ratio", "slow_down_layer_time", "slow_down_min_speed", "outer_wall_speed", "inner_wall_speed")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def both_ways(a, b):
    return float(max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()))


def geometry_check():
    """CAD statement: the meshes stored in the projects are the issued meshes, rigidly placed."""
    out = {"method": "largest distance from any vertex of one mesh to the nearest vertex of the other, both ways [mm]"}
    objs = pc.project_objects(zipfile.ZipFile(PKG / "CT4_01B_process_reference.3mf"))
    for f in ("catal", "dil"):
        t = np.array(json.loads((PKG / "settings" / f"CT4_{f}.placement.json").read_text())["t"])
        issued = read_stl(str(pc.ISSUED / "stl" / f"CT4_{f}.stl"))
        o = objs[f"CT4_{f}.stl"]
        out[f"01B CT4_{f}.stl"] = {"issued": f"stl/CT4_{f}.stl", "issued_triangles": len(issued), "project_triangles": o["triangles"],
                                   "placement": "translation only (rotation 0)", "translation_mm": t.tolist(),
                                   "vertex_distance_issued_plus_translation_vs_project_on_bed_mm": both_ways(issued.reshape(-1, 3) + t, o["vertices_bed"])}
    objs = pc.project_objects(zipfile.ZipFile(PKG / "CT4_01A_process_reference.3mf"))
    xml = zipfile.ZipFile(pc.ISSUED / "3mf" / "01A_kucuk_parcalar.3mf").read("3D/3dmodel.model").decode()
    for attrs, body in re.findall(r"<object ([^>]*)>(.*?)</object>", xml, re.S):
        name = re.search(r'name="([^"]+)"', attrs)
        v = np.array(re.findall(rf'<vertex x="({pc._NUMBER})" y="({pc._NUMBER})" z="({pc._NUMBER})"', body), float)
        if name is None or name.group(1) not in objs or not len(v):
            out[f"01A issued object {attrs[:40]}"] = "not matched by name"
            continue
        o = objs[name.group(1)]
        centre = (v.min(0) + v.max(0)) / 2          # Bambu Studio stores each mesh about its bounding-box centre
        out[f"01A {name.group(1)}"] = {
            "issued": "3mf/01A_kucuk_parcalar.3mf", "issued_triangles": len(re.findall("<triangle ", body)), "project_triangles": o["triangles"],
            "placement": "slicer arrangement: rotation about Z and translation (build item transform in the project)",
            "build_item_transform": o["build_item"],
            "vertex_distance_issued_about_bbox_centre_vs_project_object_frame_mm": both_ways(v - centre, o["vertices_local"])}
    return out


def project_info(plate):
    p = PKG / f"CT4_{plate}_process_reference.3mf"
    z = zipfile.ZipFile(p)
    ps = json.loads(z.read("Metadata/project_settings.config"))
    res = json.loads((PKG / "settings" / f"{plate}_slicer_result.json").read_text())
    pl = res["sliced_plates"][0]
    objs = pc.project_objects(z)
    flat = {k: json.loads((PKG / "settings" / f"{plate}_{k}.json").read_text()) for k in ("machine", "process", "filament")}
    def norm(v):   # first value, number formatting removed: 1.0 = 1, 100 = 100%, 0.5x0.5 = 0.5,0.5
        s = str(v[0] if isinstance(v, list) and v else v).rstrip("%")
        parts = re.split("[x,]", s) if re.fullmatch(r"[-0-9.x,]+", s) else [s]
        return [float(p) if re.fullmatch(r"-?\d+(\.\d+)?", p) else p for p in parts]
    skip = ("name", "from", "inherits", "version", "type", "setting_id", "filament_id", "instantiation",
            "print_settings_id", "printer_settings_id", "filament_settings_id")      # identity fields the CLI fills in
    mismatch = sorted(k for part in flat.values() for k, v in part.items() if k in ps and k not in skip and norm(ps[k]) != norm(v))
    return {
        "file": p.name, "contains": {"geometry": sorted(n for n in z.namelist() if n.startswith("3D/")),
                                     "placements": "3D/3dmodel.model (build items, components) and Metadata/model_settings.config",
                                     "project_settings": "Metadata/project_settings.config", "project_settings_keys": len(ps),
                                     "gcode": "Metadata/plate_1.gcode", "gcode_bytes": z.getinfo("Metadata/plate_1.gcode").file_size,
                                     "gcode_sha256": hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()},
        "zip_members": {i.filename: i.file_size for i in z.infolist()},
        "objects": {n: {"triangles": o["triangles"], "mesh_to_bed_transform_rows": np.round(o["composed"][:, :3], 6).tolist()} for n, o in objs.items()},
        "settings_identity_and_key_values": {k: ps.get(k) for k in KEYS},
        "flattened_inputs": {k: f"settings/{plate}_{k}.json" for k in ("machine", "process", "filament")},
        "flattened_input_keys_whose_value_differs_in_the_saved_project": mismatch,
        "flattened_input_comparison_rule": "first value of each key, number formatting ignored (1.0 = 1, 100 = 100%, 0.5x0.5 = 0.5,0.5); "
                                           "name/from/inherits/version and the three *_settings_id identity fields not compared",
        "saved_project_settings_copy": f"settings/{plate}_project_settings_as_saved.json",
        "overrides_vs_profile_default": json.loads((PKG / "settings" / f"{plate}_overrides.json").read_text()),
        "profile_default_process": f"settings/{plate}_process_profile_default.json",
        "command_line": (PKG / "settings" / f"{plate}_cmdline.txt").read_text().strip(),
        "slicer_result": {"return_code": res["return_code"], "error_string": res["error_string"], "total_time_s": round(pl["total_predication"]),
                          "model_time_s": round(pl["main_predication"]), "filament_g": round(pl["filaments"][0]["total_used_g"], 3),
                          "warning_message": pl.get("warning_message", "")},
    }


names = [n for n in (sys.argv[1].split(",") if len(sys.argv) > 1 else []) if n] + [Path.home().name]
files = sorted(p for p in PKG.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != "manifest.json")
scan = scan_files(files, names)
zip_local = ROOT / "outputs/tools/bambustudio_win/Bambu_Studio_win-v02.09.02.62-20261124164959.zip"
ZIP_SHA = "e99a704660a25beadfe4fb6a0ca18f9e4ecabcf044e9a8da002ed9365921d343"
sums = {}
for line in (pc.ISSUED / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
    parts = line.split()
    if len(parts) >= 2:
        sums[parts[-1].lstrip("*./")] = parts[0]
issued = {}
for p in sorted(list((pc.ISSUED / "stl").glob("*.stl")) + list((pc.ISSUED / "3mf").glob("*.3mf"))):
    rel = str(p.relative_to(pc.ISSUED))
    h = sha(p)
    issued[rel] = {"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": h,
                   "matches_kit_SHA256SUMS": (sums[rel] == h) if rel in sums else "not listed in SHA256SUMS",
                   "used_as_input": rel in ("stl/CT4_catal.stl", "stl/CT4_dil.stl", "3mf/01A_kucuk_parcalar.3mf")}
manifest = {
    "package": "CT4 clevis specimen p2: process reference (two saved Bambu Studio projects with their G-code, and the inspection of that G-code)",
    "status": {
        "summary": "reference process, not the operator's print; operator nozzle, plate type, filament and settings unknown; no print made with this project",
        "cad": "geometry is the issued CT4_clevis_specimen_p2 geometry, unchanged (see geometry_check)",
        "slicing": "every number comes from the G-code inside the two projects or from the slicer's result file",
        "physical": "nothing: no part was printed, measured or tested with these projects",
        "gui": "the projects were written and re-read by the Bambu Studio command line only; they were not opened in the graphical application",
    },
    "slicer": {"name": "Bambu Studio", "version": "02.09.02.62", "route": "Windows portable zip, bambu-studio.exe command line, started from WSL",
               "portable_zip": {"url": "https://github.com/bambulab/BambuStudio/releases/download/v02.09.02.62/Bambu_Studio_win-v02.09.02.62-20261124164959.zip",
                                "bytes": 434154787, "sha256": ZIP_SHA,
                                "source_of_these_values": "reports/prototype_13in_20261118/full_rotor_20261202/manufacturing/MANUFACTURING_NOTES.md, section 1",
                                "local_copy_rehashed_now": (sha(zip_local) == ZIP_SHA and zip_local.stat().st_size == 434154787) if zip_local.exists()
                                else "local copy not present"},
               "not_in_package": "the slicer binary; the tools expect it extracted at <repo>/outputs/tools/bambustudio_win/x"},
    "profiles": {"machine": "Bambu Lab P1S 0.4 nozzle", "process_parent": "0.20mm Standard @BBL X1C", "filament": "Generic PLA",
                 "note": "system profiles of that release; inherits/include chain flattened by tools/flatten_profile.py; the process is stored "
                         "as user preset 'CT4 process reference <plate>' inheriting the system profile"},
    "issued_inputs": issued,
    "geometry_check": geometry_check(),
    "projects": {plate: project_info(plate) for plate in ("01B", "01A")},
    "local_path_scan": {
        "patterns": GENERIC_TEXT + f"; plus {len(names)} user name(s) of the build machines (given on the command line, not recorded here)",
        "scope": "every file of this folder and every member (content, member name, comment, extra field) of the two .3mf zips",
        "files_scanned": len(scan), "zip_members_scanned": sum(v.get("zip_members_scanned", 0) for v in scan.values()),
        "hits": {str(Path(k).relative_to(PKG)): v for k, v in scan.items() if v["hit_count"]},
        "action": "none needed in the projects: the CLI wrote no path into any member (object names are bare file names); "
                  "command lines are stored with the repository prefix replaced by <repo>/",
    },
    "files": {str(p.relative_to(PKG)): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in files},
}
(PKG / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
print("files", len(files), "scan hits", {k: v["hit_count"] for k, v in manifest["local_path_scan"]["hits"].items()})
print(json.dumps(manifest["geometry_check"], indent=0)[:1800])
for plate in ("01B", "01A"):
    i = manifest["projects"][plate]
    print(plate, i["settings_identity_and_key_values"]["print_settings_id"], i["settings_identity_and_key_values"]["inherits_group"],
          "mismatch keys:", i["flattened_input_keys_whose_value_differs_in_the_saved_project"], i["slicer_result"])
print("zip rehash:", manifest["slicer"]["portable_zip"]["local_copy_rehashed_now"], "| issued vs SHA256SUMS:",
      {k: v["matches_kit_SHA256SUMS"] for k, v in issued.items()})
