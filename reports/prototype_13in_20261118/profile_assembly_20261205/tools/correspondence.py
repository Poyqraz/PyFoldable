"""Is the short specimen the selected rotor's joint, and is that joint the reference's? Measured on the exported solids.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/correspondence.py A1

Three pairs of solids are compared inside the knuckle (a cylinder about the pin axis, a little wider than the wall
radius, so the specimen's clamp block, load tab and cut ends stay outside): the selected design's specimen parts
(hinge frame, the files the contact model reads) against the full rotor's parts brought into the hinge frame, and
against the reference specimen's parts. For each pair: both volumes inside the region, and how far points of each
body's surface lie from the other's surface (share within 0.01 mm, the largest distance, where the far points are). Reads private STEP files; writes numbers only (``correspondence.json``).
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

HERE = alt.HERE
MARGIN_MM = 1.0                                               # the region's radius beyond the wall radius


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def specimen_parts(b3d, c):
    name = c["spec"].name
    fe = c["priv"] / f"fe_{name.lower()}"
    files = {k: fe / f"{name}_{k}_hinge.step" for k in ("catal", "dil")}
    return {k: b3d.import_step(str(f)) for k, f in files.items()}, {k: {"file": f.name, "sha256": sha(f)} for k, f in files.items()}


def pair(region, a, b, n: int = 1200, tol: float = 0.01, flat_u=None) -> dict:
    """Both solids cut to the region; then points of each one's surface (its tessellation's vertices, which lie on the
    surface) measured against the other's faces by the kernel. A boolean of two bodies whose skins nearly coincide is
    what the kernel fails on, so no common volume is formed."""
    import numpy as np
    b3d = cad._b3d()
    ia, ib = (b3d.Compound(clevis._bool("&", x, region)) for x in (a, b))      # a cut by a plain cylinder: this boolean completes
    out = {"volume_a_mm3": clevis.volume(ia), "volume_b_mm3": clevis.volume(ib), "tolerance_mm": tol}
    for tag, x, y in (("a_on_b", ia, ib), ("b_on_a", ib, ia)):
        v, _ = cad.tessellate(x, tol=0.05, angular_tol=0.2)
        v = v[np.linspace(0, len(v) - 1, min(n, len(v))).round().astype(int)]
        skin = b3d.Shell(y.faces())
        d = np.array([b3d.Vertex(*map(float, q)).distance_to(skin) for q in v])
        far = v[d > tol]
        # where the far points are, said without publishing the blade's extents: how far they lie beyond the specimen's print flat (the
        # joint's edge clip on the fold side). A positive value for every far point means the flat is the difference; None: no far point
        beyond = None if not len(far) or flat_u is None else (flat_u[1] * (far[:, 0] - flat_u[0]))
        out[tag] = {"points": int(len(v)), "within_tolerance_share": float((d <= tol).mean()), "largest_mm": float(d.max()), "p99_mm": float(np.percentile(d, 99)),
                    "far_points": int(len(far)),
                    "far_points_all_beyond_the_print_flat": None if beyond is None else bool((beyond > -0.05).all()),
                    "far_points_beyond_the_print_flat_mm": None if beyond is None else float(beyond.max())}
    return out


def main(key: str):
    b3d = cad._b3d()
    c, ref = alt.context(key), alt.context("R0")
    spec = c["spec"]
    a = json.loads((c["out"] / "alternative_full.json").read_text(encoding="utf-8"))
    pl = a["placement"]
    loc = b3d.Plane(origin=tuple(pl["pin_point_P"]), x_dir=tuple(pl["e1_chord"]), z_dir=tuple(pl["n_pin_axis"])).location
    R = spec.wall_radius_mm + MARGIN_MM
    fr = clevis.frame(c["d"], spec)
    # the print flat as ``clevis.specimen`` cuts it on a blended joint: the plane u = const 1.5 mm inside the fold-side edge, and the side
    # beyond it (-u for a forward fold)
    cut = max(spec.edge_clip_mm, 1.5)
    flat = (-(fr["to_le_mm"] - cut), -1.0) if spec.fold > 0 else (fr["to_te_mm"] - cut, 1.0)
    region = b3d.Pos(0.0, 0.0, -20.0) * b3d.Solid.make_cylinder(R, 40.0)
    sp, sp_files = specimen_parts(b3d, c)
    rotor = {"catal": loc.inverse() * b3d.import_step(str(c["out"] / "step" / "ic_kanat.step")),
             "dil": loc.inverse() * b3d.import_step(str(c["out"] / "step" / "dis_kanat.step"))}
    out = {"schema": "pyfoldable.prototype.specimen_correspondence/1", "physical_qualification": False, "design": spec.name, "key": key,
           "region": f"a cylinder about the pin axis, {MARGIN_MM:g} mm wider than the joint's wall radius and 40 mm long: the knuckle; fixtures and cut ends lie outside",
           "specimen_files": sp_files,
           "rotor_files": {k: {x: a["files"][f][x] for x in ("sha256", "bytes", "volume_mm3", "solids")} for k, f in (("catal", "ic_kanat.step"), ("dil", "dis_kanat.step"))},
           "specimen_against_full_rotor": {k: pair(region, sp[k], rotor[k], flat_u=flat) for k in ("catal", "dil")}}
    if key != "R0":
        rsp, rsp_files = specimen_parts(b3d, ref)
        out["reference_specimen_files"] = rsp_files
        out["specimen_against_reference_specimen"] = {k: pair(region, sp[k], rsp[k]) for k in ("catal", "dil")}
        out["reference"] = ref["spec"].name
    (HERE / "correspondence.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    for block in ("specimen_against_full_rotor", "specimen_against_reference_specimen"):
        for k, p in out.get(block, {}).items():
            print(block, k, f"{p['volume_a_mm3']:.2f} / {p['volume_b_mm3']:.2f} mm3;", " ".join(
                f"{t}: {100 * p[t]['within_tolerance_share']:.1f} % within {p['tolerance_mm']} mm, largest {p[t]['largest_mm']:.3f}, far beyond the flat {p[t]['far_points_all_beyond_the_print_flat']} "
                f"({p[t]['far_points_beyond_the_print_flat_mm']})"
                for t in ("a_on_b", "b_on_a")))


if __name__ == "__main__":
    main(sys.argv[1])
