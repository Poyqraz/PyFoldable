"""Export the specimen's two bodies in the hinge frame (pin axis = z through the origin, span = y) for the FE model.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/fe_geometry.py
"""
import json
from pathlib import Path

import build123d as b3d

from pyfoldable.prototype import clevis, design as pd, explore

root = Path.cwd()
out = Path(__file__).resolve().parents[1] / "fe"
out.mkdir(exist_ok=True)
spec = clevis.ClevisSpec()
d = clevis.reference_design(root)
sp = clevis.specimen(d, spec)
back = sp["meta"]["location"].inverse()
for name, key in (("catal", "inner"), ("dil", "outer")):
    b3d.export_step(back * sp[key], str(out / f"{spec.name}_{name}_hinge.step"))
s = spec
meta = {"kit_sha256": clevis.identity(d, spec), "frame": "hinge frame: x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis)",
        "units": "mm", "hole_diameter_mm": s.hole_diameter_mm, "pin_diameter_mm": s.pin_diameter_mm, "tongue_mm": s.tongue_mm,
        "cheek_mm": s.cheek_mm, "axial_gap_mm": s.axial_gap_mm, "thickness_mm": s.thickness_mm, "lap_radius_mm": s.lap_radius_mm,
        "wall_radius_mm": s.wall_radius_mm, "root_length_mm": s.root_length_mm, "tab_lever_mm": sp["meta"]["tab_lever_mm"],
        "clamp_hole_to_pin_mm": sp["meta"]["clamp_hole_to_pin_mm"], "clamp_from_v_mm": -(s.wall_radius_mm + s.root_length_mm + clevis.SPECIMEN_STUB_MM[0]),
        "tab_hole_mm": clevis.TAB_HOLE_MM, "stop_lever_mm": sp["meta"]["stop_lever_mm"],
        "volumes_mm3": {"catal": sp["inner"].volume, "dil": sp["outer"].volume}}
(out / "fe_geometry.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
print(json.dumps(meta, indent=1))
