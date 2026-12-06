"""FE geometry of a specimen with the faces that lie on one surface merged.

Why: the tongue part of a blended joint carries seams on its flat face: the plane is cut by the skin in more than one
boolean, and each leaves its own approximation of the same intersection curve. Where two of them run side by side
there is a strip face (about 0.3 um wide in this record's joints, 2 to 3 um in the designs solved before, which
meshed), and where they part there is a wedge with a tip angle near zero. gmsh puts a tetrahedron with a 180 degree
angle on either and MAPDL refuses the element ("The EN command cannot store element ..., because of an element shape
error"), which ends the run while the mesh is read. That is a mesh-input failure, not a strength result and not a
licence failure.

What: ``ShapeUpgrade_UnifySameDomain`` (edges and faces, B-splines not concatenated) on the two hinge-frame STEP
bodies: neighbouring faces on one plane, cylinder or spline surface become one face, and the seams between them go.
No surface is rebuilt and nothing is moved; the volume is checked. The copies go to ``fe_<name>/merged/`` and
``fe_geometry.json`` gets ``step_folder``, the FE tools' existing way to read the bodies from another folder. The print
files (STL, 3MF) are not touched.

usage: fe_merge.py <specimen name>      (private candidates folder)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
from pyfoldable.prototype import cad, clevis  # noqa: E402

SMALL_FACE_MM2 = 0.05           # reported before and after
VOLUME_TOLERANCE = 1e-6         # relative: merging faces must not change the body


def small_faces(shape) -> list:
    return sorted(float(f.area) for f in shape.faces() if f.area < SMALL_FACE_MM2)


def merge(path: Path, out: Path) -> dict:
    b3d = cad._b3d()
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    before = b3d.import_step(str(path))
    u = ShapeUpgrade_UnifySameDomain(before.wrapped, True, True, False)
    u.Build()
    after = clevis._solid(u.Shape(), path.name)
    v0, v1 = clevis.volume(before), clevis.volume(after)
    if abs(v1 - v0) > VOLUME_TOLERANCE * v0:
        raise SystemExit(f"{path.name}: merging faces changed the volume ({v0} -> {v1} mm3)")
    b3d.export_step(after, str(out))
    return {"faces": [len(before.faces()), len(after.faces())], "edges": [len(before.edges()), len(after.edges())], "volume_mm3": [v0, v1],
            "faces_under_0p05_mm2": {"before_mm2": small_faces(before), "after_mm2": small_faces(after)},
            "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}


def main(argv):
    name = argv[1]
    fe = REPO / "outputs/private/source/candidates" / name / f"fe_{name.lower()}"
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    (fe / "merged").mkdir(exist_ok=True)
    done = {}
    for part in ("catal", "dil"):
        src = fe / f"{name}_{part}_hinge.step"
        done[part] = merge(src, fe / "merged" / src.name)
        print(part, done[part]["faces"], done[part]["faces_under_0p05_mm2"], flush=True)
    geo["step_folder"] = "merged"
    geo["step_note"] = {"what": "the two bodies with neighbouring faces on one surface merged (ShapeUpgrade_UnifySameDomain: edges and faces, "
                                "splines not concatenated); nothing is moved or rebuilt. The as-built bodies beside this file carry seams on "
                                "the tongue's flat face (a strip under a micrometre wide and a wedge) that the mesher turns into degenerate "
                                "elements",
                        "tool": "fold_dynamics_20261205/tools/fe_merge.py", "bodies": done}
    (fe / "fe_geometry.json").write_text(json.dumps(geo, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
