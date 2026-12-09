"""Does more fold angle make the packed rotor smaller? The envelope of both blades folded, by angle, on the exported solids.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/envelope.py A1

Both outer blades are turned about their pin axes by the same angle and the extreme points of every body are read on
a fine tessellation (the kernel's own boxes of spline skins are loose). Angles beyond the design's first contact are
geometric what-ifs: the bodies are allowed to overlap there, because the question is what the envelope WOULD be if a
relief let the blade go that far. Writes ``outputs/private/<record>/envelope_<KEY>_private.json`` (every extent) and
``envelope_<KEY>.json`` here: the public form of ``public()``, without any extent of the open or packed rotor.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev  # noqa: E402
from pyfoldable.prototype import cad  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[2] / "outputs/private/fold_dynamics_20261205"
ANGLES = (0.0, 60.0, 80.0, 87.0, 97.0, 107.0, 120.0, 140.0)
NEAR_DEG = (87.0, 110.0)                   # packed states near the fold end: only between these are changes published in per cent
WITHHELD = ("rows[].box_xyz_mm", "rows[].plan_box_smallest_area_mm", "rows[].plan_area_mm2", "rows[].radius_about_axis_mm", "rows[].box_volume_cm3",
            "rows[].against_87deg (lengths in mm; every ratio for a fold outside 87 to 110 deg)")


def public(out: dict) -> dict:
    """The committed form of the record: no extent of the open or packed rotor (owner's instruction of 2026-12-08).

    The packed length is twice the hinge radius plus the joint's wall radius, and the wall radius is a published fraction of the
    source blade's chord: a packed length, a radius about the axis or a blade part's extent gives that chord back. So does a ratio
    to the open rotor (its length is the published diameter) or to a far what-if fold (its width follows from the published outer
    span). Kept: what changes at which angle, and changes in per cent between packed states near the fold end, where neither
    state's size follows from a published value."""
    ref = next(r for r in out["rows"] if r["fold_deg"] == 87.0)
    rows = []
    for r in out["rows"]:
        a = r["against_87deg"]
        row = {"fold_deg": r["fold_deg"], "beyond_first_contact": r["beyond_first_contact"],
               "length_unchanged_from_87deg": bool(abs(a["length_mm"]) < 0.05), "radius_unchanged_from_87deg": bool(abs(a["radius_mm"]) < 0.05),      # 0.05 mm: the tessellation
               "plan_area_smaller_than_at_87deg": bool(a["plan_area_ratio"] < 0.995)}
        if NEAR_DEG[0] <= r["fold_deg"] <= NEAR_DEG[1]:
            row["against_87deg_percent"] = {name: round(100.0 * (r["box_xyz_mm"][i] / ref["box_xyz_mm"][i] - 1.0), 2) + 0.0 for name, i in (("length", 1), ("width", 0), ("height", 2))}
            row["against_87deg_percent"]["plan_area"] = round(100.0 * (a["plan_area_ratio"] - 1.0), 2) + 0.0        # + 0.0: no "-0.0"
        rows.append(row)
    return {**{k: out[k] for k in ("schema", "physical_qualification", "key", "design", "what")}, "rows": rows, "note": out["note"],
            "withheld": {"keys": list(WITHHELD), "reason": "extents of the open and packed rotor, and ratios from which they follow, give the source blade's chord at the joint "
                                                             "back (packed length = twice hinge radius plus wall radius; the wall radius is a published fraction of the chord)",
                         "full_record": f"envelope_{out['key']}_private.json in the owner's private engineering package (not committed)"}}


def main(key: str):
    b3d = cad._b3d()
    c = rev.context(key)
    rec = json.loads((c["out"] / "alternative_full.json").read_text(encoding="utf-8"))
    pl = rec["placement"]
    limit = HERE / f"fold_limit_{key}.json"                       # the bisected first contact when it exists, else the one-degree sweep
    first_contact = json.loads(limit.read_text(encoding="utf-8"))["first_contact_deg"] if limit.exists() else rec["nominal_fold"]["first_contact_deg"]
    P, n = np.array(pl["pin_point_P"]), np.array(pl["n_pin_axis"])
    load = lambda name: cad.tessellate(b3d.import_step(str(c["out"] / "step" / name)), tol=0.05, angular_tol=0.2)[0]      # noqa: E731
    inner, outer, hub = load("ic_kanat.step"), load("dis_kanat.step"), load("gobek.step")
    turn = lambda v: v * np.array([-1.0, -1.0, 1.0])              # noqa: E731  the second blade: 180 deg about the rotor axis

    def folded(v, deg):
        a = np.radians(pl["fold_sign"] * deg)
        q = v - P
        return P + q * np.cos(a) + np.cross(n, q) * np.sin(a) + np.outer(q @ n, n) * (1.0 - np.cos(a))      # Rodrigues about the pin axis
    rows = []
    for deg in ANGLES:
        o = folded(outer, deg)
        pts = np.vstack([inner, turn(inner), hub, o, turn(o)])
        size = pts.max(axis=0) - pts.min(axis=0)
        # the smallest cylinder about the rotor axis and the smallest box in plan whatever its turn about that axis
        best = min(((np.ptp(pts[:, 0] * np.cos(t) + pts[:, 1] * np.sin(t)), np.ptp(-pts[:, 0] * np.sin(t) + pts[:, 1] * np.cos(t))) for t in np.radians(np.arange(0.0, 180.0, 0.5))),
                   key=lambda wh: wh[0] * wh[1])
        rows.append({"fold_deg": deg, "box_xyz_mm": size.tolist(), "plan_box_smallest_area_mm": sorted(best, reverse=True), "plan_area_mm2": best[0] * best[1],
                     "radius_about_axis_mm": float(np.hypot(pts[:, 0], pts[:, 1]).max()), "box_volume_cm3": float(np.prod(size) / 1000.0),
                     "beyond_first_contact": bool(deg > first_contact - 1e-9)})
    ref = next(r for r in rows if r["fold_deg"] == 87.0)
    for r in rows:
        r["against_87deg"] = {"length_mm": r["box_xyz_mm"][1] - ref["box_xyz_mm"][1], "width_mm": r["box_xyz_mm"][0] - ref["box_xyz_mm"][0],
                              "plan_area_ratio": r["plan_area_mm2"] / ref["plan_area_mm2"], "radius_mm": r["radius_about_axis_mm"] - ref["radius_about_axis_mm"]}
    out = {"schema": "pyfoldable.prototype.packed_envelope/1", "physical_qualification": False, "key": key, "design": rec["name"],
           "what": "both outer blades folded by the same angle; extreme points on a tessellation (0.05 mm); placeholder hub", "rows": rows,
           "note": "angles beyond the checked fold are what-ifs with overlapping bodies: they say what a relief could buy, not that the fold is possible"}
    PRIVATE.mkdir(parents=True, exist_ok=True)
    (PRIVATE / f"envelope_{key}_private.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    (HERE / f"envelope_{key}.json").write_text(json.dumps(public(out), indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"{r['fold_deg']:5.0f} deg  box {r['box_xyz_mm'][0]:6.1f} x {r['box_xyz_mm'][1]:6.1f} x {r['box_xyz_mm'][2]:5.1f}  plan {r['plan_box_smallest_area_mm'][0]:6.1f} x {r['plan_box_smallest_area_mm'][1]:6.1f}"
              f"  radius {r['radius_about_axis_mm']:6.1f}  vs 87: length {r['against_87deg']['length_mm']:+6.1f} width {r['against_87deg']['width_mm']:+6.1f} area x{r['against_87deg']['plan_area_ratio']:.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
