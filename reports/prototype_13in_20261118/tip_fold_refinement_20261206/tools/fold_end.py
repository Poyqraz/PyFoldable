"""The three fold-end angles of a design and the clearance of its blades along the whole fold, on its solids.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/fold_end.py C1 [--angles ...]

Three angles that must not be confused:

deliberate stop      where the designed pad meets its facet: first common volume of the solids *as designed* (bisection)
incidental contact   where anything else would touch: first common volume of the same joint built *without* pad and facet
clearance-limited    the largest fold at which the two blades, outside the knuckle, are still the required normal distance
                     apart (again without pad and facet): a minimum distance between surfaces, not a length along a path

A design without a stop (B3) has no first one; its fold ends on the incidental contact. The clearance is the smallest
distance between the inner blade outside the wall cylinder and the outer blade's outboard half outside it (the tongue in
its slot, the tail in its pocket and the pin in its holes are designed gaps and are left out), from the kernel's
shape-to-shape distance. It is tabulated from the open pose to the fold end, closer together toward the end, so a
minimum on the way would show. Rigid nominal solids of the short joint on stubs of 30 and 40 mm: no play, no print
deviation; play is the played-motion record's.

Public ``fold_end_<KEY>.json``: the stop's angles (for a design without a stop its first contact), common volumes, which
angles were unresolved, and the comparisons as yes or no. The distances by angle, the clearance-limited angle and, for a
design with a stop, the incidental-contact angle are in ``outputs/private/.../fold_end_<KEY>_private.json``: beside the
clearance in millimetres an angle margin gives the joint's radius, which is source-derived.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

NOISE_MM3 = 1e-6
STOP_DISTANCE_TOLERANCE_MM = 0.02          # "the requirement is kept at the stop" is read with this tolerance (plan offset against a 3D distance)
STOP_ANGLE_TOLERANCE_DEG = 0.05            # and "the stop comes before the clearance limit" with this one
REQUIRED_CLEARANCE_MM = clevis.FOLD_STOP_CLEAR_MM
STUBS = (30.0, 40.0)


def common(joint, deg):
    try:
        return clevis.volume(clevis._bool("&", joint["inner"], clevis.outer_at(joint, joint["spec"].fold * deg)))
    except clevis.KernelFailure:
        return None


def first_contact(joint, lo, hi, steps=14):
    """Bisection on the common volume between a clear angle and a touching one; a kernel failure counts as contact and is listed."""
    rows, failed = [], []
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        v = common(joint, mid)
        rows.append({"deg": mid, "common_mm3": v})
        if v is None:
            failed.append(mid)
        if v is None or v > NOISE_MM3:
            hi = mid
        else:
            lo = mid
    return lo, hi, rows, failed


def bracket(joint, start, stop, step=1.0):
    lo = None
    for deg in np.arange(start, stop + 1e-9, step):
        v = common(joint, float(deg))
        if v is None or v > NOISE_MM3:
            return lo, float(deg)
        lo = float(deg)
    return lo, None


def blades_outside_the_knuckle(b3d, joint):
    """(inner blade outside the wall cylinder, outer blade's outboard half outside it), each in its own open pose."""
    _, _, sector = clevis._local(b3d)
    s, loc = joint["spec"], joint["meta"]["location"]
    g = lambda shape: clevis._w(shape).Moved(loc.wrapped)          # noqa: E731
    Rw = s.wall_radius_mm
    inner = clevis._bool("&", joint["inner"], g(sector(Rw + 0.05, 300.0, 0.0, 360.0, -60.0, 60.0)))
    outer = clevis._bool("&", joint["outer"], g(sector(Rw + 0.05, 300.0, 0.0, 180.0, -60.0, 60.0)))
    return b3d.Compound(inner), b3d.Compound(outer)


def main(key, angles=None):
    b3d = cad._b3d()
    c = ref.context(key)
    d, spec = c["d"], c["spec"]
    stop = spec.fold_stop_deg
    joint = clevis.build(d, spec, stub_mm=STUBS)
    bare = clevis.build(d, replace(spec, name=spec.name + "-bare", fold_stop_pad_mm=0.0), stub_mm=STUBS) if stop and spec.fold_stop_pad_mm > 0 else joint
    plan = clevis.fold_plan(d, spec)
    out = {"schema": "pyfoldable.prototype.fold_end/1", "physical_qualification": False, "key": key, "design": spec.name, "bodies": f"short joint, stubs of {STUBS[0]:g} and {STUBS[1]:g} mm",
           "noise_floor_mm3": NOISE_MM3, "required_clearance_mm": REQUIRED_CLEARANCE_MM,
           "required_clearance_what": "smallest distance between the two blades' surfaces outside the knuckle (a normal distance, not a length along the fold's path)",
           "plan_first_contact_of_the_uncut_corner_deg": plan["first_contact_deg"], "kernel_failures_deg": []}
    start = max(60.0, float(int(plan["first_contact_deg"])) - 3.0)   # the way there is covered by the distance table below and by the design's own sweep
    # ---- as designed: the stop (or, without one, the incidental contact)
    lo, hi = bracket(joint, start, 140.0)
    if hi is None or lo is None:
        raise SystemExit(f"{key}: no contact between {start:g} and 140 deg")
    lo, hi, rows, failed = first_contact(joint, lo, hi)
    out["kernel_failures_deg"] += failed
    name, hidden = "deliberate_stop" if stop else "incidental_contact", {}
    out[name] = {"designed_deg": stop or None, "last_clear_deg": lo, "first_contact_deg": hi, "common_volume_by_angle": sorted(rows, key=lambda r: r["deg"])}
    if stop:
        sol = clevis._bool("&", joint["inner"], clevis.outer_at(joint, spec.fold * (hi + 0.3)))
        pieces = (joint["meta"]["location"].inverse() * b3d.Compound(sol)).solids()
        out[name]["contact_just_past_the_stop"] = {"pieces": len(pieces), "common_mm3": [clevis.volume(p) for p in pieces[:3]],
                                                   "what": "0.3 deg past the first contact: the number of separate contact pieces and their volumes. Where the piece "
                                                           "lies (on the pad) is in the private record and in the SolidWorks probe"}
        hidden["contact_extent_along_the_pin_axis_mm"] = [p.bounding_box().size.Z for p in pieces[:3]]
        lo_b, hi_b = bracket(bare, max(start, stop - 3.0), 140.0, 0.5)
        if hi_b is None or lo_b is None:
            raise SystemExit(f"{key}: the joint without its pad shows no contact up to 140 deg")
        lo_b, hi_b, rows_b, failed_b = first_contact(bare, lo_b, hi_b)
        out["kernel_failures_deg"] += failed_b
        hidden["incidental_contact"] = {"last_clear_deg": lo_b, "first_contact_deg": hi_b, "common_volume_by_angle": sorted(rows_b, key=lambda r: r["deg"])}
        out["incidental_contact"] = {"what": "the same joint built without pad and facet", "later_than_the_stop": bool(lo_b > hi),
                                     "angle": "owner-private record (beside the clearance in millimetres it gives the joint's radius)"}
    end = (hidden.get("incidental_contact") or out["incidental_contact"])["last_clear_deg"]
    # ---- the blades' distance along the fold (without pad and facet), denser toward the end
    inner_b, outer_b = blades_outside_the_knuckle(b3d, bare)
    ax, f = bare["meta"]["axis"], spec.fold
    dist = lambda deg: float(inner_b.distance_to(outer_b.rotate(ax, float(f * deg))))     # noqa: E731
    grid = angles or sorted({0.0, 15.0, 30.0, 45.0, 60.0, 75.0, *(round(end - x, 4) for x in (12.0, 8.0, 5.0, 3.0, 2.0, 1.5, 1.0, 0.7, 0.5, 0.3, 0.2, 0.1, 0.05))})
    table = [{"deg": a, "distance_mm": dist(a)} for a in grid if 0.0 <= a <= end]
    # the clearance-limited angle: where the distance falls to the requirement (it falls steadily over the last degrees)
    below = [r["deg"] for r in table if r["distance_mm"] < REQUIRED_CLEARANCE_MM and r["deg"] > 45.0]
    above = [r["deg"] for r in table if r["distance_mm"] >= REQUIRED_CLEARANCE_MM and (not below or r["deg"] < min(below))]
    limited = None
    if below and above:
        a, b = max(above), min(below)
        for _ in range(12):
            m = 0.5 * (a + b)
            a, b = (m, b) if dist(m) >= REQUIRED_CLEARANCE_MM else (a, m)
        limited = a
    elif above and not below:
        limited = end                                               # never below the requirement before contact (cannot be: listed for completeness)
    open_gap = table[0]["distance_mm"]
    on_the_way = min((r["distance_mm"] for r in table if 5.0 <= r["deg"] <= end - 5.0), default=None)
    private = {"key": key, "design": spec.name, "distance_by_angle": table, "clearance_limited_deg": limited, "open_pose_distance_mm": open_gap,
               "smallest_distance_between_5_deg_and_5_deg_before_the_end_mm": on_the_way, "wall_radius_mm": spec.wall_radius_mm, "plan": plan,
               "fold_stop_meta": joint["meta"].get("fold_stop"), **hidden}
    if stop:
        private["distance_at_the_stop_mm"] = dist(stop)
        out["clearance_at_the_stop"] = {"without_pad_and_facet_at_least_the_requirement": bool(private["distance_at_the_stop_mm"] >= REQUIRED_CLEARANCE_MM - STOP_DISTANCE_TOLERANCE_MM),
                                        "tolerance_mm": STOP_DISTANCE_TOLERANCE_MM,
                                        "note": "the bite's face is set off by the requirement in plan, so at the stop the distance equals the requirement by construction; "
                                                "it is read within the tolerance, and the measured value is in the private record"}
        out["stop_before_the_clearance_limit"] = None if limited is None else bool(hi <= limited + STOP_ANGLE_TOLERANCE_DEG)
        out["stop_before_the_clearance_limit_tolerance_deg"] = STOP_ANGLE_TOLERANCE_DEG
    out["clearance_along_the_fold"] = {"samples": len(table), "from_deg": 0.0, "to": "0.05 deg before the contact of the joint without pad and facet",
                                       "window_of_the_statement_below": "from 5 deg of fold to 5 deg before that contact; nearer the end the distance falls to the requirement and under it",
                                       "smallest_between_5_deg_and_5_deg_before_the_end_is_at_least_the_requirement": None if on_the_way is None else bool(on_the_way >= REQUIRED_CLEARANCE_MM),
                                       "distances_and_the_clearance_limited_angle": "owner-private record"}
    out["limits"] = ["rigid nominal solids of the short joint", "no play and no print deviation (see the played-motion record)", "sampled angles; bisection brackets are stated",
                     "a kernel failure counts as contact and is listed, never as clear"]
    (ref.HERE / f"fold_end_{key}.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    ref.PRIVATE.mkdir(parents=True, exist_ok=True)
    (ref.PRIVATE / f"fold_end_{key}_private.json").write_text(json.dumps(private, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(key, name, "last clear", round(lo, 4), "first contact", round(hi, 4), "| incidental", None if not stop else (round(hidden["incidental_contact"]["last_clear_deg"], 4), round(hidden["incidental_contact"]["first_contact_deg"], 4)),
          "| clearance-limited", None if limited is None else round(limited, 3), "| open gap", round(open_gap, 3), "| smallest on the way", None if on_the_way is None else round(on_the_way, 3),
          "| at the stop", None if not stop else round(private["distance_at_the_stop_mm"], 3), "| failures", out["kernel_failures_deg"], flush=True)
    for r in table:
        print("   %8.3f deg  %7.3f mm" % (r["deg"], r["distance_mm"]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
