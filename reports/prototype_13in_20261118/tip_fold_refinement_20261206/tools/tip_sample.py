"""The outer 30 mm of an outer blade as a body of its own: for looking at the tip in a slicer (a manufacturing sample only).

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/tip_sample.py B3 C1

The exported ``dis_kanat.step`` is cut by the plane 30 mm inboard of the tip radius; STEP and STL of the piece go to
``outputs/private/tip_fold_refinement_20261206/<KEY>/tip_sample/`` (source-derived geometry: owner-private). The flat it is
cut on is not a print flat of the blade and the piece carries no load path: it answers how the tip slices, nothing else.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

LENGTH_MM = 30.0


def main(keys):
    b3d = cad._b3d()
    for key in keys:
        c = ref.context(key)
        tip = c["d"].planform.tip_radius_mm
        solid = b3d.import_step(str(c["out"] / "step" / "dis_kanat.step"))
        box = b3d.Solid.make_box(400.0, LENGTH_MM + 5.0, 400.0, b3d.Plane(origin=(-200.0, tip - LENGTH_MM, -200.0)))
        piece = clevis._solid(clevis._bool("&", solid, box), "tip sample")
        out = (ref.PRIVATE if key in ref.REVISIONS else ref.PRIVATE / "base") / key / "tip_sample"
        out.mkdir(parents=True, exist_ok=True)
        b3d.export_step(piece, str(out / f"uc_ornegi_{key}.step"))
        b3d.export_stl(piece, str(out / f"uc_ornegi_{key}.stl"), tolerance=0.01, angular_tolerance=0.1)
        files = {p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size} for p in sorted(out.glob("uc_ornegi_*"))}
        (out / "tip_sample.json").write_text(json.dumps({"physical_qualification": False, "key": key, "design": c["spec"].name, "length_mm": LENGTH_MM,
                                                         "volume_mm3": clevis.volume(piece), "valid_single_solid": bool(piece.is_valid() and len(piece.solids()) == 1),
                                                         "what": "the outer 30 mm of the outer blade, cut on a plane: a slicing sample of the tip, no load path",
                                                         "files": files}, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(key, out, round(clevis.volume(piece), 2), "mm3", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
