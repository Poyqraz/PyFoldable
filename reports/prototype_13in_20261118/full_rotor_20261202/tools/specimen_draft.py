"""Design draft of a candidate's short joint specimen (not an issued kit: no protocol, no predictions, no pins).

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/specimen_draft.py B 0.70 interface

The same specimen construction as the issued kits (``clevis.specimen``: 12 mm of blade inboard, 14 mm outboard, clamp
block and load tab) on the candidate's own blade and joint, in the issued print pose (both parts on the fold-side
edge flat). Writes STEP (hinge-frame assembly, open), STL (print pose) and ``specimen.json`` with a coarse fold sweep
to ``candidates/<name>/specimen/``. The pins and clip are those of the CT4 kit when the pin interface is kept.
"""
import hashlib
import json
import sys
from pathlib import Path

from pyfoldable.prototype import cad, clevis, rotor_family as rf

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parents[1]
P13 = ROOT / "reports/prototype_13in_20261118"
family, fraction, hardware = sys.argv[1], float(sys.argv[2]), sys.argv[3]
origin = next((a for a in sys.argv[4:] if a in rf.ORIGINS), None)
ct4 = clevis.ClevisSpec(**json.loads((P13 / "CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])
dims, d, spec = rf.candidate(ROOT, ct4, family, fraction, hardware, origin)
out = HERE / "candidates" / spec.name / "specimen"
out.mkdir(parents=True, exist_ok=True)
b3d = cad._b3d()
# outboard stub 15 mm, not the kits' 14: at 14 mm the kernel returns an invalid tongue solid for this blade (13, 15, 20 mm build)
STUB_MM = (12.0, 15.0)
sp = clevis.specimen(d, spec, stub_mm=STUB_MM)
inner, outer = clevis.print_oriented(sp)
files = {}
for name, shape, kind in (("catal", sp["inner"], "step"), ("dil", sp["outer"], "step"), ("catal", inner, "stl"), ("dil", outer, "stl")):
    path = out / f"{spec.name}_{name}.{kind}"
    if kind == "step":
        b3d.export_step(shape, str(path))
    else:
        b3d.export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
    files[path.name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
sw = clevis.sweep(sp, step_deg=5.0)
size = lambda s: [s.bounding_box().size.X, s.bounding_box().size.Y, s.bounding_box().size.Z]     # noqa: E731
same_pin = all(getattr(spec, k) == getattr(ct4, k) for k in ("pin_diameter_mm", "hole_clearance_mm", "tongue_mm", "cheek_mm", "axial_gap_mm"))
doc = {"kind": "pyfoldable.prototype.specimen_draft/1", "status": "design draft: not an issued kit, not sliced by the operator, not printed",
       "name": spec.name, "identity": rf.identity(d, spec, dims), "joint_sha256": clevis.identity(d, spec),
       "stub_mm": list(STUB_MM), "print": clevis.print_layer_axes(spec), "print_base": sp["meta"]["print_base"],
       "print_pose_size_mm": {"catal": size(inner), "dil": size(outer)}, "volume_mm3": {"catal": clevis.volume(inner), "dil": clevis.volume(outer)},
       "tab_lever_mm": sp["meta"]["tab_lever_mm"], "clamp_hole_to_pin_mm": sp["meta"]["clamp_hole_to_pin_mm"],
       "sweep": {k: v for k, v in sw.items() if k != "rows"},
       "hardware": ("the printed pins (Ø4.7 / 4.8 / 4.9) and clip of the CT4 kit's plate 01A: pin, hole, tongue, cheek and slot gap are the "
                    "issued CT4 values" if same_pin else "own pins needed: the pin interface differs from CT4"),
       "files": files, "physical_qualification": False}
(out / "specimen.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
print(spec.name, "specimen", doc["print_pose_size_mm"], "fold clear to", sw["clear_to_deg"], "stop engages", sw["stop_engages"], "failed", sw["failed_poses_deg"])
