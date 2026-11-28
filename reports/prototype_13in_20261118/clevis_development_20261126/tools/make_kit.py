"""Generate the operator package of the selected clevis/tongue specimen and its ZIP.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/make_kit.py
"""
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from pyfoldable.prototype import clevis, clevis_kit, design as pd, explore

root = Path.cwd()
spec = clevis.ClevisSpec()
folder = root / f"reports/prototype_13in_20261118/{spec.name}_clevis_specimen"
if (folder / "SHA256SUMS").exists():                     # the kit is issued: its folder is an archive
    raise SystemExit(f"{spec.name}'s package is issued and archived; it is not regenerated.")
d = clevis.reference_design(root)
# the contact solution of this joint, when there is one: its elastic stretch goes into the protocol
fe_path, contact = Path(__file__).resolve().parents[1] / "fe" / "fe_results.json", None
if fe_path.exists():
    fe = json.loads(fe_path.read_text(encoding="utf-8"))
    runs = [r for r in fe.get("runs", []) if isinstance(r, dict) and r.get("converged") and r.get("force_n") == 80.0
            and r.get("friction") == 0.2 and abs(r.get("force_balance_error_n", 1e9)) <= 0.8]
    if fe.get("kit_sha256") == clevis.identity(d, spec) and runs:
        fine = min(runs, key=lambda r: r["h_hole_mm"])
        contact = {"force_n": fine["force_n"], "tab_displacement_mm": fine["tab_displacement_y_mm"],
                   "source": "ANSYS MAPDL, clevis_development_20261126/fe"}
# export beside the committed package and swap only after a complete export
fresh = folder.with_name(folder.name + ".new")
if fresh.exists():
    shutil.rmtree(fresh)
out = clevis_kit.export_package(d, spec, fresh, contact_solution=contact)
if folder.exists():
    shutil.rmtree(folder)
fresh.rename(folder)
p = out["predictions"]
print("package", len(out["files"]), "kit", p["kit_design_sha256"][:12], "fold clear to", p["fold"]["clear_to_deg"],
      "law", round(p["fold"]["law_travel_deg"], 1), "failed", p["fold"]["failed_poses_deg"], flush=True)
for name, x, y, z in out["dims"]:
    print(f"  {name}: {x:.1f} x {y:.1f} x {z:.1f}", flush=True)
dest = root / "outputs" / f"{spec.name}_catal_dil_numune_paketi.zip"
top = f"{spec.name}_catal_dil_numunesi"
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(folder.rglob("*")):
        if f.is_file():
            info = zipfile.ZipInfo(f"{top}/{f.relative_to(folder).as_posix()}", date_time=(2026, 11, 26, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    n = len(z.namelist())
print("zip", dest, dest.stat().st_size, n, hashlib.sha256(dest.read_bytes()).hexdigest(), flush=True)
