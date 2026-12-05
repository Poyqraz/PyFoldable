"""Write the updated operator package of the issued CT4 specimen: the same parts, protocol revision 2.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/tools/make_package.py

The issued package (``CT4_clevis_specimen``) is read and never written. The new package goes beside it as
``CT4_clevis_specimen_p2``; ``clevis_kit.export_package(issued=...)`` refuses to write it unless every printable file
the code produces holds what the issued one holds (STL: the same bytes; 3MF: the same archive members apart from the
exporter's random object UUIDs), and the package then carries the issued geometry files themselves.
The specimen's fold sweep is the issued package's (the same specimen of the same joint identity). The model values
come from ``fe_ct4/fe_cases.json`` of this record (second contact model: print axes from the print transform).
"""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from pyfoldable.prototype import clevis, clevis_kit
from pyfoldable.prototype import design as pd

root = Path.cwd()
base = root / "reports/prototype_13in_20261118"
issued = base / "CT4_clevis_specimen"
folder = base / "CT4_clevis_specimen_p2"
here = Path(__file__).resolve().parents[1]

rec = json.loads((issued / "spec.json").read_text(encoding="utf-8"))
old = json.loads((issued / "predictions.json").read_text(encoding="utf-8"))
d = pd.from_json(json.dumps(rec["reference_design"]))
spec = clevis.ClevisSpec(**rec["clevis"])
assert clevis_kit.kit_identity(d, spec, 1) == old["kit_design_sha256"], "the issued kit is not what the code gives at protocol 1"
assert clevis.identity(d, spec) == old["joint_sha256"]
before = {p.relative_to(issued).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(issued.rglob("*")) if p.is_file()}

fe = json.loads((here / "fe_ct4" / "fe_cases.json").read_text(encoding="utf-8"))
assert fe["geometry"]["print"] == json.loads(json.dumps(clevis.print_layer_axes(spec))), "the solutions' print axes are not this joint's"
plan = clevis_kit.load_plan(spec, clevis_kit.PROTOCOL)
contact = clevis_kit.contact_summary(fe, old["joint_sha256"], old["geometry"]["tab_lever_mm"], d.operating.safety_factor,
                                     plan["flap_steps_n"][-1], "ANSYS MAPDL, ct4_test_readiness_20261127/fe_ct4/fe_cases.json", plan=plan)
assert contact is not None, "fe_cases.json is not this joint's"
sweep = {k: old["fold"][k] for k in ("law_travel_deg", "clear_to_deg", "first_contact_deg", "step_deg", "open_overlap_mm3", "stop_engages",
                                    "failed_poses_deg")}
fresh = folder.with_name(folder.name + ".new")
if fresh.exists():
    shutil.rmtree(fresh)
try:
    out = clevis_kit.export_package(d, spec, fresh, sweep=sweep, contact_solution=contact, protocol=clevis_kit.PROTOCOL, issued=issued)
except Exception:
    shutil.rmtree(fresh, ignore_errors=True)             # a refused package leaves nothing behind
    raise
after = {p.relative_to(issued).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(issued.rglob("*")) if p.is_file()}
assert before == after, "the issued package changed"
if folder.exists():
    shutil.rmtree(folder)
fresh.rename(folder)
p = out["predictions"]
same = p["issued_kit"]["geometry_files_identical"]
print("package", len(out["files"]), "kit", p["kit_design_sha256"][:12], "protocol", p["protocol_revision"], "issued", p["issued_kit"]["kit_design_sha256"][:12],
      "| geometry files identical to the issued kit:", len(same), flush=True)
for c in contact["checks"]:
    print("  check", c["step"], "| run", c.get("run"), "| solved", c.get("pins_solved_mm"), "missing", c.get("pins_missing_mm"),
          "|", c.get("criterion_label"), c.get("label"), c.get("demand_mpa"), "| util", c.get("utilisation_with_safety_factor"), flush=True)
unsolved = [c["step"] for c in contact["steps"] if c.get("run") is None]
print("  steps", len(contact["steps"]), "unsolved", unsolved, flush=True)
dest = root / "outputs" / "CT4_catal_dil_numune_paketi_p2.zip"
dest.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(folder.rglob("*")):
        if f.is_file():
            info = zipfile.ZipInfo(f"CT4_catal_dil_numunesi_p2/{f.relative_to(folder).as_posix()}", date_time=(2026, 11, 27, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    n = len(z.namelist())
print("zip", dest, dest.stat().st_size, n, hashlib.sha256(dest.read_bytes()).hexdigest(), flush=True)
