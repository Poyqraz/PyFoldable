"""Geometry file of a joint for the second contact model: the earlier ``fe_geometry.json`` plus the print frames.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/tools/fe_frames.py <candidate>

Reads ``clevis_surface_strength_20261127/fe_<candidate>/fe_geometry.json`` (kept as it is), checks that it belongs to
the candidate's joint, and writes ``fe_<candidate>/fe_geometry.json`` beside this record with

- ``print``: for each body the hinge-frame direction of the bed normal (the layer-stacking direction) and the turn
  that brings the body into its print pose, from ``clevis.print_layer_axes`` (the transform ``print_oriented`` applies);
- ``step_folder``: where the unchanged STEP files of the two bodies are (they are not copied).

No solid is built: the geometry is the one already exported, byte for byte.
"""
import json
import sys
from pathlib import Path

from pyfoldable.prototype import clevis

OUT = Path(__file__).resolve().parents[1]
OLD = OUT.parent / "clevis_surface_strength_20261127"
sys.path.insert(0, str(OLD / "tools"))
import study  # noqa: E402

name = sys.argv[1]
spec = study.spec_of(name)
d = clevis.reference_design(Path.cwd())
src = OLD / f"fe_{name.lower()}"
geo = json.loads((src / "fe_geometry.json").read_text(encoding="utf-8"))
assert geo["kit_sha256"] == clevis.identity(d, spec), "the stored geometry is not this joint's"
if name != "CT1":                                             # CT1's STEP files are those of the first record (identical bytes)
    step = f"../../clevis_surface_strength_20261127/fe_{name.lower()}"
else:
    step = "../../clevis_development_20261126/fe"
from pyfoldable.prototype import clevis_kit  # noqa: E402
geo.update({"candidate": name, "skin": spec.skin, "print": clevis.print_layer_axes(spec), "step_folder": step,
            "print_note": "bed normal of each body in the hinge frame (x chord toward the trailing edge, y span outboard, z pin axis); "
                          "the layers stack along it. From clevis.print_layer_axes, i.e. the rotation clevis.print_oriented applies",
            "printed_pin_diameters_mm": list(clevis_kit.printed_pins(spec))})
dest = OUT / f"fe_{name.lower()}"
dest.mkdir(exist_ok=True)
(dest / "fe_geometry.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")
if not list((dest / step).resolve().glob("*_dil_hinge.step")):
    raise SystemExit(f"no STEP bodies of {name} in {(dest / step).resolve()}: the contact model cannot be meshed from there")
print(name, "print frames", {k: (v["axis"], v["bed_normal_hinge"]) for k, v in geo["print"].items()}, "| STEP in", step,
      "| found", [f.name for f in (dest / step).resolve().glob("*_hinge.step")])
