"""The STEP files SolidWorks wrote from its native parts, imported again and laid against the generator's own exports.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/reimport.py C1

Reads ``outputs/private/tip_fold_refinement_20261206/<KEY>/step/{dis_kanat,ic_kanat_kok}.step`` (the generator's) and
``.../solidworks_<KEY>/{dis_kanat_sw,ic_kanat_kok_sw}.step`` (exported by SolidWorks from the parts it had imported). For each
pair: one valid solid each, volumes, the volume that is in one body and not in the other, the bounding boxes. For the outer
blade also the tip: cuts over the outer 10 % of the tip radius, the leading and trailing edge of the two bodies against each
other, and whether the re-exported leading edge still runs one way (no residual protrusion). Differences only: nothing here
is blade geometry. Writes ``reimport_<KEY>.json``.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

PAIRS = (("dis_kanat.step", "dis_kanat_sw.step"), ("ic_kanat_kok.step", "ic_kanat_kok_sw.step"))


def edges(b3d, solid, radii):
    rows = []
    for r in radii:
        sec = solid.intersect(b3d.Plane(origin=(0, float(r), 0), z_dir=(0, 1, 0)))
        x = np.array([p.X for e in sec.edges() for p in (e.position_at(t) for t in np.linspace(0.0, 1.0, 240))])
        rows.append((x.min(), x.max()))
    return np.array(rows)


def main(key):
    b3d = cad._b3d()
    c = ref.context(key)
    tip = c["d"].planform.tip_radius_mm
    out = {"schema": "pyfoldable.prototype.step_reimport/1", "physical_qualification": False, "key": key, "design": c["spec"].name,
           "what": "the generator's STEP export against the STEP that SolidWorks 2023 wrote from the native part it had made of it (AP214)", "pairs": {}}
    for own, again in PAIRS:
        pa, pb = c["out"] / "step" / own, ref.PRIVATE / f"solidworks_{key}" / again
        a, b = b3d.import_step(str(pa)), b3d.import_step(str(pb))
        va, vb = clevis.volume(a), clevis.volume(b)
        row = {"sha256": {own: hashlib.sha256(pa.read_bytes()).hexdigest(), again: hashlib.sha256(pb.read_bytes()).hexdigest()},
               "valid_single_solid": {own: bool(len(a.solids()) == 1 and a.solids()[0].is_valid()), again: bool(len(b.solids()) == 1 and b.solids()[0].is_valid())},
               "faces": {own: len(a.faces()), again: len(b.faces())}, "volume_ratio": vb / va, "volume_difference_mm3": vb - va}
        try:
            row["in_one_body_only_mm3"] = clevis.volume(clevis._bool("-", a, b)) + clevis.volume(clevis._bool("-", b, a))
        except clevis.KernelFailure as exc:
            row["in_one_body_only_mm3"] = None
            row["unresolved"] = f"the difference of the two bodies could not be formed ({str(exc)[:80]}): not counted as equal"
        ba, bb = a.bounding_box(), b.bounding_box()
        row["largest_bounding_box_difference_mm"] = float(max(abs(p - q) for p, q in zip((*ba.min, *ba.max), (*bb.min, *bb.max))))
        if own.startswith("dis_kanat"):
            radii = [float(r) for r in np.arange(0.90 * tip, tip - 1e-6, 0.25)] + [tip - 0.02]
            ea, eb = edges(b3d, a, radii), edges(b3d, b, radii)
            row["tip"] = {"cuts": len(radii), "largest_leading_edge_difference_mm": float(np.abs(ea[:, 0] - eb[:, 0]).max()),
                          "largest_trailing_edge_difference_mm": float(np.abs(ea[:, 1] - eb[:, 1]).max()),
                          "largest_step_back_of_the_re_exported_leading_edge_mm": float(max(0.0, -np.diff(eb[:, 0]).min())),
                          "re_exported_leading_edge_runs_one_way": bool(-np.diff(eb[:, 0]).min() < 1e-3)}
        out["pairs"][own] = row
        print(own, json.dumps({k: v for k, v in row.items() if k != "sha256"}, default=float), flush=True)
    out["limits"] = ["two CAD files compared: no print and no measurement", "sampled cuts 0.25 mm apart over the outer 10 % of the tip radius"]
    (ref.HERE / f"reimport_{key}.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
