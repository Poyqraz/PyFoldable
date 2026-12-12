"""Where and when the fold first closes, in length units: the first interfering feature of one design's joint.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/fold_limit.py A1 [--full]

The short joint of the design (or, with ``--full``, the full blades) is folded about its pin axis. The first-contact
angle is refined by bisection on the common volume of the two printed bodies with no volume threshold beyond the
kernel's own noise floor (stated). The common solid a degree past first contact is then located in the hinge frame
(u chord, v span, w pin axis): its extent, its distance from the pin axis and which layer it lies in name the
feature. With that radius the angular margin becomes a clearance along the path: clearance(angle) = radius x
(first contact - angle). A volume below a threshold is not a clearance; this is.
Rigid nominal solids, no play, no print deviation. Writes ``fold_limit_<KEY>.json`` (public: angles, common
volumes, layer names, radii as ratios to the wall radius) and the same with the lengths beside it in
``outputs/private/fold_dynamics_20261205/fold_limit_<KEY>_private.json``: the contact radius in millimetres, the
clearance along the path and the fold angle that leaves the required clearance give the joint's wall radius back, and
with the travel law that is the source blade's edge distance.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "profile_assembly_20261205" / "tools"))
import alt  # noqa: E402
from alt import cd  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

NOISE_MM3 = 1e-6                                              # common volumes below this are the kernel's noise, not material
REQUIRED_CLEARANCE_MM = 0.5                                   # print deviation (about 0.2 mm on each part) plus a tenth: a stated requirement, not a measurement


def common(joint, deg):
    try:
        return clevis.volume(clevis._bool("&", joint["inner"], clevis.outer_at(joint, joint["spec"].fold * deg)))
    except clevis.KernelFailure:
        return None


def locate(joint, deg):
    """Extent of the common solid in the hinge frame, its radius from the pin axis and the layer it lies in."""
    b3d = cad._b3d()
    s = joint["spec"]
    shape = b3d.Compound(clevis._bool("&", joint["inner"], clevis.outer_at(joint, s.fold * deg)))
    local = joint["meta"]["location"].inverse() * shape
    out = []
    for solid in local.solids():
        v, _ = cad.tessellate(solid, tol=0.01, angular_tol=0.1)
        if not len(v):
            continue
        rho = np.hypot(v[:, 0], v[:, 1])
        w0, w1 = float(v[:, 2].min()), float(v[:, 2].max())
        slot = 0.5 * s.tongue_mm + s.axial_gap_mm
        layer = ("tongue layer (between the cheeks)" if max(abs(w0), abs(w1)) <= slot + 1e-6 else
                 "cheek layer, +w" if w0 >= slot - 1e-6 else "cheek layer, -w" if w1 <= -slot + 1e-6 else "through the knuckle (tongue and cheek layers)")
        ang = math.degrees(math.atan2(float(v[:, 1].mean()), float(v[:, 0].mean()))) % 360.0
        out.append({"volume_mm3": clevis.volume(solid), "radius_from_pin_mm": [float(rho.min()), float(rho.max())], "w_mm": [w0, w1], "layer": layer,
                    "polar_angle_deg": ang, "side": "fold side (leading edge for a forward fold)" if (np.sign(v[:, 0].mean()) == -s.fold) else "far side",
                    "radius_over_wall_radius": [float(rho.min() / s.wall_radius_mm), float(rho.max() / s.wall_radius_mm)],
                    "radius_over_lap_radius": [float(rho.min() / s.lap_radius_mm), float(rho.max() / s.lap_radius_mm)]})
    return sorted(out, key=lambda x: -x["volume_mm3"])


PRIVATE_KEYS = ("clearance_along_the_path_mm", "usable_fold_deg_with_required_clearance")


def public(out: dict) -> dict:
    """The record without the lengths that give the wall radius back."""
    doc = {k: v for k, v in out.items() if k not in PRIVATE_KEYS}
    # one ratio only: the two radii's ratio with the public radial gap would give both radii back
    doc["common_solids_one_degree_past_first_contact"] = [{k: v for k, v in w.items() if k not in ("radius_from_pin_mm", "radius_over_lap_radius")}
                                                           for w in out["common_solids_one_degree_past_first_contact"]]
    doc["clearance"] = ("the clearance along the contact point's path by angle, and the fold angle that leaves the required clearance, are in the "
                        "owner-private record (they give the joint's wall radius in millimetres)")
    return doc


def main(key, full=False):
    c = alt.context(key) if key in alt.ALTERNATIVES else __import__("rev").context(key)
    spec = c["spec"]
    joint = clevis.build(c["d"], spec) if full else clevis.build(c["d"], spec, stub_mm=cd.STUB_MM)
    lo, hi = None, None
    rows = []
    for deg in np.arange(60.0, 150.0, 1.0):
        v = common(joint, float(deg))
        rows.append({"deg": float(deg), "common_mm3": v})
        if v is None or v > NOISE_MM3:
            hi = float(deg)
            break
        lo = float(deg)
    if hi is None or lo is None:
        raise SystemExit(f"{key}: no first contact between 60 and 150 deg (lo {lo}, hi {hi})")
    for _ in range(14):                                         # 1 deg / 2^14: far below any print tolerance
        mid = 0.5 * (lo + hi)
        v = common(joint, mid)
        rows.append({"deg": mid, "common_mm3": v})
        if v is None or v > NOISE_MM3:
            hi = mid
        else:
            lo = mid
    first = hi
    where = locate(joint, first + 1.0)
    rho = where[0]["radius_from_pin_mm"][1] if where else None
    clear = lambda deg: None if rho is None else rho * math.radians(first - deg)                 # noqa: E731
    usable = None if rho is None else first - math.degrees(REQUIRED_CLEARANCE_MM / rho)
    out = {"schema": "pyfoldable.prototype.fold_limit/1", "physical_qualification": False, "key": key, "design": spec.name, "bodies": "full blades" if full else "short joint",
           "noise_floor_mm3": NOISE_MM3, "last_clear_deg": lo, "first_contact_deg": first, "common_volume_by_angle": sorted(rows, key=lambda r: r["deg"]),
           # an angle at which the kernel gave no common volume counts as contact (never as clear): if one is listed, the first contact may be its doing
           "kernel_failures_deg": sorted(r["deg"] for r in rows if r["common_mm3"] is None),
           "common_solids_one_degree_past_first_contact": where,
           "clearance_along_the_path_mm": {f"{d:g}": clear(d) for d in (first - 5.0, first - 2.0, first - 1.0, 87.0, 86.0) if d <= first},
           "required_clearance_mm": REQUIRED_CLEARANCE_MM,
           "required_clearance_basis": "stated requirement: about 0.2 mm of print deviation on each of the two parts plus 0.1 mm; nothing measured",
           "usable_fold_deg_with_required_clearance": usable, "design_travel_law_deg": joint["meta"]["design_travel_deg"],
           "limits": ["rigid nominal solids", "no play, no print deviation", "the feature is named from the common solid's place, not from a face identity"]}
    name = f"fold_limit_{key}{'_full' if full else ''}"
    private = alt.REPO / "outputs/private/fold_dynamics_20261205"
    (private / f"{name}_private.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    (HERE / f"{name}.json").write_text(json.dumps(public(out), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(key, "last clear", round(lo, 4), "first contact", round(first, 4), "| usable with", REQUIRED_CLEARANCE_MM, "mm:", None if usable is None else round(usable, 2))
    for wsol in where[:4]:
        print("  ", {k: (round(v, 3) if isinstance(v, float) else [round(x, 3) for x in v] if isinstance(v, list) else v) for k, v in wsol.items()})


if __name__ == "__main__":
    main(sys.argv[1], "--full" in sys.argv)
