"""Export a candidate's specimen bodies in the hinge frame (pin axis = z through the origin, span = y) for the FE model.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/fe_geometry.py <candidate>

Writes ``fe_<candidate>/`` (lower case) in the folder above this file: the two STEP files and ``fe_geometry.json``.
"""
import json
import sys
from pathlib import Path

import build123d as b3d

from pyfoldable.prototype import clevis

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402

name = sys.argv[1]
root = Path.cwd()
out = Path(__file__).resolve().parents[1] / f"fe_{name.lower()}"
out.mkdir(exist_ok=True)
spec = study.spec_of(name)
d = clevis.reference_design(root)
sp = clevis.specimen(d, spec)
back = sp["meta"]["location"].inverse()
for part, key in (("catal", "inner"), ("dil", "outer")):
    b3d.export_step(back * sp[key], str(out / f"{spec.name}_{part}_hinge.step"))
s, m = spec, sp["meta"]
ld = clevis.loads(clevis.build(d, spec), 6000.0)
meta = {"kit_sha256": clevis.identity(d, spec), "candidate": name, "skin": s.skin,
        "frame": "hinge frame: x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis)",
        "units": "mm", "hole_diameter_mm": s.hole_diameter_mm, "pin_diameter_mm": s.pin_diameter_mm, "tongue_mm": s.tongue_mm,
        "cheek_mm": s.cheek_mm, "axial_gap_mm": s.axial_gap_mm, "thickness_mm": s.thickness_mm, "lap_radius_mm": s.lap_radius_mm,
        "wall_radius_mm": s.wall_radius_mm, "root_length_mm": s.root_length_mm, "tab_radius_mm": s.tab_radius_mm,
        "tail_reach_mm": s.tail_reach_mm, "tail_half_angle_deg": s.tail_half_angle_deg, "radial_gap_mm": s.radial_gap_mm,
        "tab_lever_mm": m["tab_lever_mm"], "clamp_hole_to_pin_mm": m["clamp_hole_to_pin_mm"],
        "clamp_from_v_mm": -(s.wall_radius_mm + s.root_length_mm + clevis.SPECIMEN_STUB_MM[0]), "tab_hole_mm": clevis.TAB_HOLE_MM,
        "stop_lever_mm": m["stop_lever_mm"], "cheek_band_uv_mm": m.get("cheek_band_uv_mm"),
        "printed_pin_diameters_mm": [round(s.pin_diameter_mm - x, 2) for x in (0.3, 0.2, 0.1)],
        "volumes_mm3": {"catal": sp["inner"].volume, "dil": sp["outer"].volume},
        # the full outer blade's resultants at the 6000 rpm reference case, for the load cases
        "reference_case": {"rpm": 6000.0, "pin_force_n": ld["pin_force_inplane_n"], "seating_moment_nmm": ld["seating_moment_nmm"],
                           "pin_couple_nmm": ld["pin_couple_nmm"], "pin_axial_force_n": ld["pin_axial_force_n"],
                           "outer_mass_g": ld["outer_mass_g"]}}
(out / "fe_geometry.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
print(json.dumps(meta, indent=1))
