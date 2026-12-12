"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

The return spring as a part (owner-private output): a music-wire torsion spring on the S3C sleeve, on the pressure side
(-w, the nut side) of each R13B joint. Its manufacturing definition, its rate with the legs' compliance, torques and
stresses with the maker's usual tolerances, the axial stack it needs, and a clearance check of its legs through the fold.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/spring_part13.py [M_f_Nmm k_Nmm_per_deg] [--step]

Why this form: maps of the print solids along the pin axis show that the inner blade's cheeks cover the outer blade's
tongue over the whole lap on both faces; only a trailing strip of the tongue and the blade beyond the lap are exposed, and no
point of the outer blade inside the lap stays clear of the inner blade over the 95 deg fold. The moving leg therefore
reaches the outer blade beyond the lap, over the cheek's pressure face. A coil inside the knuckle needs more than its
thickness; a flat spiral in the tongue's face cannot be preloaded once assembled.

Clearance check: the print STLs' rays along the pin axis (``outputs/review/r13d/rays_knuckle.py``), the leg's wire as
points every 0.25 mm; at every 0.5 deg of the fold no inner-blade material may lie within the wire's radius plus a margin
across (pin play and the loaded leg's bow) and within the wire's radius plus an axial margin, for the spring at both ends of
its axial float; a control leg laid on the cheek's face must show an overlap. A ray-sampled check of the print meshes, not a
solid-model one: the coil against washer and cheek, leg A, the hub and the other blade are the native assembly's to check.
The joint's dimensions and the legs' geometry are owner-private (``spring_geometry.json``): this file holds none of them.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parents[3]

PRIV = REPO / "outputs/private/r13_autofold_20261211"
E, G = 206000.0, 81500.0                  # MPa: EN 10270-1 spring wire
RM_MIN = 2600.0                           # MPa: EN 10270-1 DH at this wire size, lower bound as recalled: the mill certificate decides
_GEOM = {}


def geometry():
    """The joint and leg dimensions (owner-private): knuckle_mm, sleeve_play_mm, space_float_mm, leg_a_mm, leg_b_mm, jog_mm,
    drop_mm, hole_a_depth_mm, hole_b_depth_mm, phi_b_deg, lateral_margin_arm_mm, lateral_margin_drop_mm, axial_margin_mm."""
    if not _GEOM:
        _GEOM.update(json.loads((PRIV / "spring_geometry.json").read_text(encoding="utf-8")))
    return _GEOM


def space_of(spec, float_mm=None):
    f = geometry()["space_float_mm"] if float_mm is None else float_mm
    return math.ceil((spec["body_length_open_mm"] + f) / 0.05 - 1e-9) * 0.05


def design(mf_nmm, k_nmm_deg, d=0.30, D=7.0, leg_b=None, leg_a=None, travel_deg=95.0, tol_torque=0.10, tol_leg_deg=10.0):
    """The spring that gives M_f at the folded stop and the rate k (N·mm/deg) with its legs: active coils from the rate.
    Leg lengths default to the private geometry's."""
    leg_a = geometry()["leg_a_mm"] if leg_a is None else leg_a
    leg_b = geometry()["leg_b_mm"] if leg_b is None else leg_b
    k_rad = k_nmm_deg * 180.0 / math.pi
    legs = (leg_a + leg_b) / (3.0 * math.pi * D)                       # the legs' bending as equivalent coils
    n = E * d ** 4 / (64.0 * D * k_rad) - legs
    pre_deg = mf_nmm / k_nmm_deg
    m0 = mf_nmm + k_nmm_deg * travel_deg
    c = D / d
    kb = (4 * c * c - c - 1) / (4 * c * (c - 1))
    sigma = lambda m: kb * 32.0 * m / (math.pi * d ** 3)
    wind_turns = (pre_deg + travel_deg) / 360.0
    d_mean_wound = D * n / (n + wind_turns)
    body = lambda turns: d * (n + 1.0 + turns)
    lo, hi = 1.0 - tol_torque, 1.0 + tol_torque
    return {"wire_mm": d, "material": "music wire EN 10270-1 DH (or ASTM A228), bright or zinc-free; or stainless EN 10270-3 1.4310 (rate x0.89, check)",
            "mean_diameter_mm": D, "inside_diameter_mm": D - d, "outside_diameter_mm": D + d, "spring_index": c,
            "active_coils": n, "legs_equivalent_coils": legs, "rate_nmm_per_deg": k_nmm_deg, "rate_nmm_per_rad": k_rad,
            "leg_a_mm": leg_a, "leg_b_mm": leg_b, "preload_angle_deg": pre_deg, "travel_deg": travel_deg,
            "torque_folded_nmm": mf_nmm, "torque_open_nmm": m0,
            "torque_band_folded_nmm": [mf_nmm * lo - k_nmm_deg * tol_leg_deg, mf_nmm * hi + k_nmm_deg * tol_leg_deg],
            "torque_band_open_nmm": [m0 * lo - k_nmm_deg * tol_leg_deg, m0 * hi + k_nmm_deg * tol_leg_deg],
            "stress_open_mpa": sigma(m0), "stress_open_over_rm_min": sigma(m0) / RM_MIN, "kb": kb,
            "stress_open_upper_band_mpa": sigma(m0 * hi + k_nmm_deg * tol_leg_deg),
            "wind_from_free_at_open_deg": pre_deg + travel_deg, "mean_diameter_at_open_mm": d_mean_wound,
            "inside_diameter_at_open_mm": d_mean_wound - d, "sleeve_od_mm": 4.5,
            "body_length_free_mm": body(0.0), "body_length_folded_mm": body(pre_deg / 360.0), "body_length_open_mm": body(wind_turns),
            "wire_length_mm": math.pi * D * (n + 0.0) + leg_a + leg_b + 3.0, "mass_g": 7.85e-3 * math.pi * d * d / 4 * (math.pi * D * n + leg_a + leg_b + 3.0),
            "tolerances": f"torque ±{tol_torque:.0%}, free leg angle ±{tol_leg_deg:g} deg (Lee's statement for 3-10 coils), coil diameter ±2 %",
            "winding": "wound so that deploying the blade winds the coil up (its diameter shrinks): the spring's torque turns the outer blade toward folded"}


def leg_b_points(spec, w_end, jog=None, drop_mm=None, step=0.25):
    """Leg B in the pin frame at the open pose: tangential off the coil's washer-side end at (D/2, 0), along +v at the end
    turn's level past the washer, a jog away from the blade, the arm to the anchor at v = leg_b, the drop toward the blade
    into its hole. Returns points (u, v, w) along the wire."""
    jog = geometry()["jog_mm"] if jog is None else jog
    drop_mm = geometry()["drop_mm"] if drop_mm is None else drop_mm
    r = spec["mean_diameter_mm"] / 2.0
    w_arm = w_end - jog
    pts = [(r, v, w_end) for v in np.arange(0.0, 3.0, step)]
    pts += [(r, 3.0 + t, w_end - jog * t) for t in np.arange(0.0, 1.0, step)]
    pts += [(r, v, w_arm) for v in np.arange(4.0, spec["leg_b_mm"], step)]
    pts += [(r, spec["leg_b_mm"], w_arm + z) for z in np.linspace(0.0, drop_mm, int(math.ceil(drop_mm / step)) + 1)]
    return np.array(pts), w_arm


def rotate(pts, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.column_stack([c * pts[:, 0] - s * pts[:, 1], s * pts[:, 0] + c * pts[:, 1], pts[:, 2]])


def _rays():
    """The ray-cast helpers of the review folder (they read the owner-private print meshes)."""
    sys.path.insert(0, str(REPO / "outputs/review/r13d"))
    import probe_knuckle as pk
    import rays_knuckle as rk
    return rk, pk


def clearance(points, ti, bi, wire_r, lateral, axial, skip_last=0):
    """Smallest axial gap between the wire and inner-blade material found within ``lateral`` across (negative: overlap)."""
    rk, _ = _rays()
    worst = (math.inf, None)
    n = len(points) - skip_last
    for (u, v, w) in points[:n]:
        for du in (-lateral, 0.0, lateral):
            for dv in (-lateral, 0.0, lateral):
                for a, b in rk.intervals(rk.hits(ti, bi, u + du, v + dv)):
                    gap = max(a - (w + wire_r), (w - wire_r) - b)
                    if gap - axial < worst[0]:
                        worst = (gap - axial, (round(u + du, 2), round(v + dv, 2), round(w, 2), round(a, 2), round(b, 2)))
    return worst


def outer_surface_at(to, bo, u, v):
    rk, _ = _rays()
    iv = rk.intervals(rk.hits(to, bo, u, v))
    return (min(a for a, _ in iv), max(b for _, b in iv)) if iv else None


def sweep_margin(pts, n_drop, ti, bi, wr, g):
    """The smallest arm and drop margins over the fold (0 to 95 deg in 0.5 deg steps): (margin, angle, where)."""
    worst_arm, worst_drop = (math.inf, None, None), (math.inf, None, None)   # inf: no inner-blade material near the wire at any angle
    for deg in np.arange(0.0, 95.0 + 1e-9, 0.5):
        p = rotate(pts, deg)
        a = clearance(p[:-n_drop], ti, bi, wr, lateral=g["lateral_margin_arm_mm"], axial=g["axial_margin_mm"])
        b = clearance(p[-n_drop:], ti, bi, wr, lateral=g["lateral_margin_drop_mm"], axial=g["axial_margin_mm"])
        if a[0] < worst_arm[0]:
            worst_arm = (a[0], deg, a[1])
        if b[0] < worst_drop[0]:
            worst_drop = (b[0], deg, b[1])
    return worst_arm, worst_drop


def check(spec):
    rk, pk = _rays()
    g = geometry()
    ti, bi = rk.binned(pk.frame(pk.read_stl(pk.PR / "print/ic_kanat_kok.stl")), 30.0)
    to, bo = rk.binned(pk.frame(pk.read_stl(pk.PR / "print/dis_kanat.stl")), 30.0)
    r = spec["mean_diameter_mm"] / 2.0
    anchor = outer_surface_at(to, bo, r, spec["leg_b_mm"])
    seat = -0.5 * g["knuckle_mm"]                                      # the cheek's pressure face (seat land)
    washer_face = seat - g["sleeve_play_mm"] - space_of(spec)
    floats = {"coil_on_cheek": seat - spec["body_length_open_mm"] + spec["wire_mm"] / 2,
              "coil_on_washer": washer_face + spec["wire_mm"] / 2}
    out = {"anchor_outer_blade_w_interval_mm": anchor, "cheek_face_w_mm": seat, "washer_face_w_mm": washer_face, "cases": {}}
    wr = spec["wire_mm"] / 2.0
    n_drop = int(math.ceil(g["drop_mm"] / 0.25)) + 1
    for name, w_end in floats.items():
        pts, w_arm = leg_b_points(spec, w_end)
        worst_arm, worst_drop = sweep_margin(pts, n_drop, ti, bi, wr, g)
        end = w_arm + g["drop_mm"]
        engage = (end - anchor[0]) if anchor else None
        out["cases"][name] = {"leg_root_w_mm": w_end, "arm_w_mm": w_arm, "leg_b_end_w_mm": end, "leg_b_engagement_mm": engage,
                              "leg_b_clear_of_hole_bottom_mm": (anchor[0] + g["hole_b_depth_mm"] - end) if anchor else None,
                              "arm_min_margin_mm": worst_arm[0], "arm_at_deg": worst_arm[1], "arm_where": worst_arm[2],
                              "drop_min_margin_mm": worst_drop[0], "drop_at_deg": worst_drop[1], "drop_where": worst_drop[2]}
    # control: the same leg with no jog and its end turn on the cheek's face must show an overlap, or the check sees nothing
    pts, _ = leg_b_points(spec, seat - spec["wire_mm"] / 2, jog=0.0)
    ctrl, _ = sweep_margin(pts, n_drop, ti, bi, wr, g)
    out["control_leg_on_the_cheek_face"] = {"arm_min_margin_mm": ctrl[0], "at_deg": ctrl[1], "detected": bool(ctrl[0] < 0.0)}
    return out


def stack_of(spec):
    g = geometry()
    space = space_of(spec)
    sleeve = g["knuckle_mm"] + g["sleeve_play_mm"] + space
    clamped = 0.5 + sleeve + 0.5 + 1.8
    return {"spring_space_mm": space, "sleeve_length_mm": sleeve, "sleeve_play_over_knuckle_mm": g["sleeve_play_mm"] + space,
            "screw": "NBK SSH-M3-10 (the SSH series has L 10: catalogue p.590)", "screw_length_mm": 10.0,
            "clamped_stack_mm": clamped, "screw_end_beyond_nut_mm": 10.0 - clamped,
            "screw_end_beyond_nut_shortest_screw_mm": 9.71 - (0.55 + sleeve + 0.55 + 1.8),
            "added_height_on_pressure_side_mm": space,
            "rule": "the sleeve is cut to the measured knuckle + its play + the spring's room; the washers stay clamped on the sleeve's ends "
                    "(metal on metal), the coil floats between the cheek's seat and the nut-side washer"}


def leg_a_angle_deg(spec):
    """Leg A's polar angle: the coil's cheek-side end, (active + wound-up) turns from leg B's end at the open pose (right-hand coil)."""
    turns = spec["active_coils"] + spec["wind_from_free_at_open_deg"] / 360.0
    return (geometry()["phi_b_deg"] - 360.0 * (turns % 1.0)) % 360.0


def step_export(spec, mf, k):
    """STEP solids for the native assembly (owner-private): per blade, the spring as two bodies (coil with leg A, which stays with
    the inner blade; leg B, which turns with the outer blade), the two drill bodies (Ø0.6: leg A into the cheek, leg B into the
    outer blade), and the S3C stack lengthened for the coil (sleeve, washers, SSH-M3-10, thin nut), all at the open pose in the
    rotor frame; blade 2 is blade 1 turned 180 deg about the rotor axis."""
    import build123d as b3d
    import inputs
    from pyfoldable.prototype import clevis_kit
    sys.path.insert(0, str(REPO / "reports/prototype_13in_20261118/full_rotor_13in_20261209/tools"))
    import parts
    c = inputs.r13.context(inputs.KEY)
    joint = parts._frame_location(c["d"], c["spec"])
    loc = joint["meta"]["location"]
    st = stack_of(spec)
    d, r = spec["wire_mm"], spec["mean_diameter_mm"] / 2.0
    g = geometry()
    seat = -0.5 * g["knuckle_mm"]
    body = spec["body_length_open_mm"]
    turns = spec["active_coils"] + spec["wind_from_free_at_open_deg"] / 360.0
    # the coil on the cheek's seat: from the seat toward -w, its cheek-side end at leg A's angle
    phi_a = math.radians(leg_a_angle_deg(spec))
    helix = b3d.Helix(pitch=(body - d) / turns, height=body - d, radius=r, center=(0, 0, seat - d / 2), direction=(0, 0, -1))
    helix = helix.rotate(b3d.Axis.Z, math.degrees(phi_a))
    start, tangent = helix @ 0.0, helix % 0.0
    coil = b3d.sweep(b3d.Plane(origin=start, z_dir=tangent) * b3d.Circle(d / 2.0), path=helix, is_frenet=True)
    coil = coil if isinstance(coil, b3d.Solid) else coil.solids()[0]

    def wire(points):
        solids = []
        for p0, p1 in zip(points, points[1:]):
            v = np.subtract(p1, p0)
            ln = float(np.linalg.norm(v))
            if ln < 1e-6:
                continue
            solids.append(b3d.Solid.make_cylinder(d / 2.0, ln, b3d.Plane(origin=tuple(p0), z_dir=tuple(v / ln))))
        solids += [b3d.Pos(*p) * b3d.Solid.make_sphere(d / 2.0) for p in points[1:-1]]
        out = solids[0]
        for s in solids[1:]:
            out = out.fuse(s)
        return out.clean()
    a0 = (r * math.cos(phi_a), r * math.sin(phi_a), seat - d / 2)
    leg_a = wire([a0, (a0[0], a0[1], seat + spec["leg_a_mm"] - d / 2)])
    w_end = seat - body + d / 2
    lb = leg_b_points(spec, w_end)[0]
    corners = [tuple(lb[0]), (r, 3.0, w_end), (r, 4.0, w_end - g["jog_mm"]), (r, spec["leg_b_mm"], w_end - g["jog_mm"]), tuple(lb[-1])]
    leg_b = wire(corners)
    anchor_w = corners[-1][2]
    drill_a = b3d.Pos(a0[0], a0[1], seat - 0.1) * b3d.Solid.make_cylinder(0.3, g["hole_a_depth_mm"] + 0.1)
    surf = json.loads((PRIV / f"return_spring_f{mf:g}_k{k:g}.json").read_text(encoding="utf-8"))["clearance"]["anchor_outer_blade_w_interval_mm"][0]
    drill_b = b3d.Pos(r, spec["leg_b_mm"], surf - 0.1) * b3d.Solid.make_cylinder(0.3, g["hole_b_depth_mm"] + 0.1)
    hw = {**clevis_kit.PIVOT_HARDWARE["S3C"]}
    hw["screw"] = {**hw["screw"], "length_mm": 10.0, "length_limits_mm": [9.71, 10.29]}
    clevis_kit.PIVOT_HARDWARE["S3C_RS"] = hw
    stack = clevis_kit.pivot_parts(joint, "S3C_RS", play_mm=st["sleeve_play_over_knuckle_mm"], turned_over=True)
    out_dir = PRIV / "spring_cad"
    out_dir.mkdir(exist_ok=True)
    files = {}
    for blade, turn in (("1", 0.0), ("2", 180.0)):
        named = {"yay_bobin_bacakA": coil.fuse(leg_a).clean(), "yay_bacakB": leg_b, "delik_A_yanak": drill_a, "delik_B_dis_kanat": drill_b}
        for name, s in named.items():
            p = out_dir / f"R13B_{name}_{blade}.step"
            b3d.export_step((loc * s).rotate(b3d.Axis.Z, turn), str(p))
            files[p.name] = {"volume_mm3": float(s.volume)}
        for name, s in stack.items():
            p = out_dir / f"R13B_RS_{name}_{blade}.step"
            b3d.export_step(s.rotate(b3d.Axis.Z, turn), str(p))
            files[p.name] = {"volume_mm3": float(s.volume)}
    meta = {"leg_a_angle_deg": leg_a_angle_deg(spec), "leg_b_leaves_at_deg": g["phi_b_deg"], "anchor_w_mm": anchor_w, "outer_surface_w_mm": surf,
            "frame": "rotor frame (blade 1 at +y), open pose; pin frame u = chord (e1), v = span (e2), w = pin axis (n) toward the suction side",
            "files": files, "stack": st}
    (out_dir / "spring_cad.json").write_text(json.dumps(meta, indent=1, default=float) + "\n", encoding="utf-8")
    return meta


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    mf, k = (float(args[0]), float(args[1])) if len(args) >= 2 else (2.0, 0.02)
    spec = design(mf, k)
    out = {"schema": "pyfoldable.r13_autofold.return_spring/1", "physical_qualification": False,
           "what": "custom music-wire torsion spring on the S3C sleeve, pressure side (nut side); a design definition: nothing made, bought or measured",
           "spec": spec}
    stack = stack_of(spec)
    out["stack"] = stack
    out["leg_a_angle_deg"] = leg_a_angle_deg(spec)
    out["clearance"] = check(spec)
    path = PRIV / f"return_spring_f{mf:g}_k{k:g}.json"
    path.write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    s = spec
    print(f"spring M_f {mf} N·mm, k {k} N·mm/deg: d {s['wire_mm']} D {s['mean_diameter_mm']} active coils {s['active_coils']:.2f}; "
          f"open {s['torque_open_nmm']:.2f} N·mm; stress {s['stress_open_mpa']:.0f} MPa ({s['stress_open_over_rm_min']:.2f} Rm); "
          f"ID at open {s['inside_diameter_at_open_mm']:.2f}; body {s['body_length_folded_mm']:.2f}-{s['body_length_open_mm']:.2f}; mass {s['mass_g']:.3f} g")
    print("stack:", stack)
    print(json.dumps(out["clearance"], indent=1, default=float))
    if "--step" in argv:
        meta = step_export(spec, mf, k)
        print("STEP:", len(meta["files"]), "files; leg A at", round(meta["leg_a_angle_deg"], 1), "deg")


if __name__ == "__main__":
    main(sys.argv[1:])
