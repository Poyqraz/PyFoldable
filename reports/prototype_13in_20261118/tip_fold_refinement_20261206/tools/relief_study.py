"""Where the fold's corner can give: distal, proximal and shared reliefs for a set of fold angles, on B3's joint.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/relief_study.py [90 95 100 105 110]

The fold ends where the two blades' fold-side corners meet just outside the wall circle (``clevis.fold_plan``). For each
angle three ways of making room are cut on one build of B3's joint (stubs of 30 and 40 mm), without pad or facet:

distal    the outer blade's shoulder corner, by the generator's own construction (``clevis._fold_stop_tools``): a plane parallel
          to the pin axis, the inner blade's outline at that pose set off by the clearance
proximal  the mirror of it on the inner blade: the outer blade's outline at that pose, set off by the same clearance
shared    both, each for half of the added angle (the two cuts do not add up: see the table)

Reported for each: what is removed (volume, mass at the print rule, share of the part), how much of the part's section on
a cylinder just outside the wall radius is left (the shoulder of the outer blade; the ring where the cheeks join the inner
blade), and the common volume of the cut bodies at angles around the target (0: clear). A cut without a pad has no stop:
contact comes later than the target by the clearance, which the table shows. Nothing is a strength result.

Public ``relief_study.json`` (target angles, volumes, masses, shares, yes or no); lengths and the angles at which a cut
body first touches (beside the clearance in millimetres they give the joint's radius) in
``outputs/private/.../relief_study_private.json``.
"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis, mass  # noqa: E402

BIG = 60.0
RING = (0.2, 0.6)                       # the section is taken on a shell this far outside the wall radius
BOTH_SITES_TO_DEG = 100.0               # beyond it only the distal cut is made: the proximal one costs more at every angle before


def half(b3d, nrm, t, offset, lo=-BIG, hi=BIG):
    c = [nrm * offset + t * lo, nrm * offset + t * hi, nrm * (offset - BIG) + t * hi, nrm * (offset - BIG) + t * lo]
    face = b3d.Face(b3d.Wire.make_polygon([b3d.Vector(float(x), float(y), -BIG) for x, y in c], close=True))
    return b3d.Solid.extrude(face, b3d.Vector(0.0, 0.0, 2.0 * BIG))


def proximal_tool(b3d, d, spec, fr, deg):
    """The mirror of the generator's bite: the inner blade's corner cut by the outer blade's outline at the pose ``deg``."""
    _, _, sector = clevis._local(b3d)
    Rw, f = spec.wall_radius_mm, spec.fold
    plan = clevis.fold_plan(d, spec, fr)
    outer = clevis.fold_outline(d, spec, 6.0, Rw + 22.0, fr, step=0.1)
    a = math.radians(f * deg)                                       # the outer outline as the inner blade sees it at that pose
    q = outer @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    rq = np.hypot(q[:, 0], q[:, 1])
    zone = (rq >= Rw + clevis.FOLD_STOP_PAD_FROM_MM) & (rq <= Rw + clevis.FOLD_STOP_PAD_FROM_MM + 2.5)
    t = q[zone][-1] - q[zone][0]
    t = t / np.linalg.norm(t)
    nrm = np.array([-t[1], t[0]])
    if (np.array([0.0, -(Rw + 15.0)]) - q[zone][0]) @ nrm < 0:      # a point of the inner blade on its span line
        nrm = -nrm
    off = float((q[zone] @ nrm).max())
    psi_b = plan["outer_on_wall_deg"] + f * deg                     # where the outer outline sits on the wall circle at that pose
    lo, hi = sorted((plan["inner_on_wall_deg"] - f * 8.0, psi_b + f * 6.0))
    return clevis._bool("&", half(b3d, nrm, t, off + clevis.FOLD_STOP_CLEAR_MM), sector(Rw - 0.01, Rw + 18.0, lo, hi, -BIG, BIG))


def main(angles):
    b3d = cad._b3d()
    c = ref.context("B3")
    d, spec = c["d"], c["spec"]
    joint = clevis.build(d, spec, stub_mm=(30.0, 40.0))
    fr, Rw, f, loc, ax = joint["meta"]["frame"], spec.wall_radius_mm, spec.fold, joint["meta"]["location"], joint["meta"]["axis"]
    _, _, sector = clevis._local(b3d)
    g = lambda shape: clevis._w(shape).Moved(loc.wrapped)          # noqa: E731
    vol = clevis.volume
    ring = g(sector(Rw + RING[0], Rw + RING[1], 0.0, 360.0, -BIG, BIG))
    fold_side_ring = g(sector(Rw + RING[0], Rw + RING[1], 180.0, 250.0, -BIG, BIG))      # the inner blade's fold-side half of that ring
    section = lambda body, zone=ring: vol(clevis._bool("&", body, zone)) / (RING[1] - RING[0])      # noqa: E731
    plan = clevis.fold_plan(d, spec, fr)
    t0 = plan["first_contact_deg"]
    inner0, outer0 = joint["inner"], joint["outer"]
    base = {"outer_mm3": vol(outer0), "inner_mm3": vol(inner0), "outer_ring_mm2": section(outer0), "inner_ring_mm2": section(inner0),
            "inner_fold_side_ring_mm2": section(inner0, fold_side_ring)}
    density = mass.printed(outer0, d).mass_g / vol(outer0)        # g per mm3 of drawn solid under the design's print rule

    def common(inner, outer, deg):
        try:
            return vol(clevis._bool("&", inner, outer.rotate(ax, float(f * deg))))
        except clevis.KernelFailure:
            return None

    def cut_outer(deg):
        bite, _, meta = clevis._fold_stop_tools(b3d, d, replace(spec, fold_stop_deg=deg, fold_stop_pad_mm=0.0), fr)
        return clevis._solid(clevis._bool("-", outer0, g(bite)), "outer, bite"), meta

    def cut_inner(deg):
        return clevis._solid(clevis._bool("-", inner0, g(proximal_tool(b3d, d, spec, fr, deg))), "inner, bite")

    def reach(a, b):
        piece = loc.inverse() * b3d.Compound(clevis._bool("-", a, b))            # sampled on its edges (a sliver's faces may not tessellate)
        r = [math.hypot(q.X, q.Y) for e in piece.edges() for q in (e.position_at(t) for t in np.linspace(0.0, 1.0, 40))]
        return max(r) - Rw if r else 0.0
    rows, private = [], {"wall_radius_mm": Rw, "base": base, "free_fold_by_distance_outside_the_wall_radius_mm_deg": plan["free_fold_by_radius_deg"], "variants": []}
    print(f"plan first contact {t0:.3f} deg; free fold by distance outside the wall radius: " + ", ".join(f"+{x:g} mm {a:.1f}" for x, a in plan["free_fold_by_radius_deg"]), flush=True)
    for deg in angles:
        for kind in ("distal", "proximal", "shared") if deg <= BOTH_SITES_TO_DEG else ("distal",):
            o_deg = deg if kind == "distal" else (0.5 * (t0 + deg) if kind == "shared" else None)
            i_deg = deg if kind == "proximal" else (0.5 * (t0 + deg) if kind == "shared" else None)
            if o_deg is not None and o_deg < t0 + 0.5 or i_deg is not None and i_deg < t0 + 0.5:
                continue
            outer, meta = cut_outer(o_deg) if o_deg is not None else (outer0, None)
            inner = cut_inner(i_deg) if i_deg is not None else inner0
            gone_o, gone_i = base["outer_mm3"] - vol(outer), base["inner_mm3"] - vol(inner)
            probes = {a: common(inner, outer, a) for a in (deg - 1.0, deg - 0.2, deg, deg + 0.5, deg + 1.0, deg + 2.0, deg + 4.0)}
            clear_to = max((a for a, v in probes.items() if v is not None and v <= 1e-6), default=None)
            touch = min((a for a, v in probes.items() if v is None or v > 1e-6), default=None)
            row = {"target_deg": deg, "kind": kind, "outer_cut_for_deg": o_deg, "inner_cut_for_deg": i_deg, "added_fold_deg": deg - t0,
                   "removed_outer_mm3": gone_o, "removed_inner_mm3": gone_i, "removed_mass_g": density * (gone_o + gone_i),
                   "outer_shoulder_section_left": section(outer) / base["outer_ring_mm2"], "inner_ring_section_left": section(inner) / base["inner_ring_mm2"],
                   "inner_fold_side_ring_section_left": section(inner, fold_side_ring) / base["inner_fold_side_ring_mm2"],
                   "outer_bite_arc_deg": None if meta is None else meta["bite_arc_deg"],
                   "clear_at_the_target": bool(clear_to is not None and clear_to >= deg), "touching_within_4_deg_past_it": touch is not None,
                   "unresolved_angles_deg": [a for a, v in probes.items() if v is None]}
            rows.append(row)
            private["variants"].append({"target_deg": deg, "kind": kind, "outer_reach_beyond_wall_mm": reach(outer0, outer), "inner_reach_beyond_wall_mm": reach(inner0, inner),
                                        "removed_share_of_the_outer_stub": gone_o / base["outer_mm3"],
                                        "common_volume_by_angle_mm3": {f"{a:g}": v for a, v in probes.items()}, "clear_at_least_to_deg": clear_to, "touching_by_deg": touch,
                                        "outer_ring_mm2": section(outer), "inner_ring_mm2": section(inner)})
            print(f"{deg:g} {kind:8s} removed outer {gone_o:7.2f} inner {gone_i:7.2f} mm3 ({1e3 * row['removed_mass_g']:.0f} mg) | sections left outer "
                  f"{100 * row['outer_shoulder_section_left']:.1f} % inner {100 * row['inner_ring_section_left']:.1f} % (fold side {100 * row['inner_fold_side_ring_section_left']:.1f} %) | "
                  f"clear to {clear_to}, touching by {touch} | reach outer {private['variants'][-1]['outer_reach_beyond_wall_mm']:.2f} inner "
                  f"{private['variants'][-1]['inner_reach_beyond_wall_mm']:.2f} mm", flush=True)
    doc = {"schema": "pyfoldable.prototype.fold_relief_study/1", "physical_qualification": False, "design": spec.name, "bodies": "short joint, stubs of 30 and 40 mm",
           "plan_first_contact_deg": t0, "free_fold_grows_with_distance_outside_the_wall_radius": bool(plan["free_fold_by_radius_deg"][-1][1] > t0),
           "clearance_mm": clevis.FOLD_STOP_CLEAR_MM, "clearance_what": "normal distance in plan between a cut face and the other blade's outline at the cut's pose",
           "sections": "share left of the part's section on a cylindrical shell 0.2 to 0.6 mm outside the wall radius (whole ring; for the inner blade also "
                       "its fold-side part between 180 and 250 deg)",
           "print_density_g_per_cm3_of_drawn_solid": 1e3 * density, "variants": rows,
           "limits": ["rigid nominal solids at sampled angles", "no pad and no facet here: a cut alone is a relief, not a stop", "sections and volumes are geometry, "
                      "not strength", "the proximal and shared cuts are made by this tool on built solids; only the distal one is a generator lever",
                      f"beyond {BOTH_SITES_TO_DEG:g} deg only the distal cut is made"]}
    (ref.HERE / "relief_study.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    ref.PRIVATE.mkdir(parents=True, exist_ok=True)
    (ref.PRIVATE / "relief_study_private.json").write_text(json.dumps(private, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main([float(a) for a in sys.argv[1:]] or [90.0, 95.0, 100.0, 105.0, 110.0])
