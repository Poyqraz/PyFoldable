"""One folding candidate on the source-derived blade, as solids: its own sections' aerodynamics, its own speed, the
complete load set at that speed, the root, the fold with a named pin, export.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/candidate.py B 0.70 ct4 [stage ...] [--workers N]
    ./venv/bin/python .../candidate.py B 0.70 interface --control [stage ...]

Arguments: family, hinge fraction h/R, joint stack (``family_study.STACKS``), optionally the arrangement
(``family_study.VARIANTS``: fold direction, pin place, lap radius); family D also takes the origin.
``--control``: the NACA2412 template parent with the earlier study's joint variant (``rotor_family.HARDWARE``) instead
of the source blade: the regression branch. It has no section polars of its own here, so only the solid stages run.

Stages (default: all, in this order; each reads what the earlier ones stored):
  polars   the candidate's thickened zone sections through the pinned XFOIL route (private store)
  aero     nonfolding parent and candidate at common thrust and forward speed; hover; an allowance for what is not modelled
  solids   build, mass, loads at the candidate's own speed, hand rows, root
  fold     fold path of the full blades at 1 deg, reach test against the rest of the rotor
  play     fits of each pin, reachable float, played poses along the fold, played travel
  export   STEP (private for a source-derived blade), view, records

Records: ``candidates/<name>/candidate.json`` here (station-level values left out, rounded) and the full record under
``outputs/private/source/candidates/<name>/``. Nothing here is a strength bound, an approved speed or a physical
result; allowables are the exploratory screening values of the earlier records. Physical qualification is false.
"""
import hashlib
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
import family_study as fs  # noqa: E402
from pyfoldable.prototype import (aero, cad, clevis, clevis_kit, clevis_motion as motion, mass,  # noqa: E402
                                  rotor_family as rf, source_blade as sb)
from pyfoldable.prototype.design import MATERIALS  # noqa: E402

STAGES = ("polars", "aero", "solids", "fold", "play", "export")
EXTRA_STAGES = ("screen", "reach")  # recompute the screening block from the stored hand rows (no solids); the reach test alone
STUB_MM = (12.0, 15.0)              # the short joint used for the play checks (as the specimen draft's stubs)
BLUFF_CD = 1.0                      # bound: drag coefficient of the knuckle on its own thickness
G = {}                              # solids shared with forked workers (set before a pool is made)


# --------------------------------------------------------------------------------------------------- setup
def setup(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = [a for a in argv if a.startswith("--")]
    family, fraction, stack = args[0], float(args[1]), args[2]
    origin = next((a for a in args[3:] if a in rf.ORIGINS), None)
    variant = next((a for a in args[3:] if a in fs.VARIANTS), "fwd55-r68")
    stages = [a for a in args[3:] if a in STAGES + EXTRA_STAGES] or list(STAGES)
    workers = int(next((argv[i + 1] for i, a in enumerate(argv) if a == "--workers"), 8))
    control = "--control" in flags
    ct4 = cm.ct4_spec()
    dims = next(g for g in rf.search_grid(family, origin) if abs(g.hinge_radius_mm / g.tip_radius_mm - fraction) < 1e-9)
    if control:
        d, spec = rf.parent_design(cm.ROOT, dims), rf.joint_spec(ct4, dims, stack)
        stages = [s for s in stages if s not in ("polars", "aero")]
    else:
        d = cm.parent(dims)
        spec = fs.joint(ct4, d, dims, stack, variant)
    pub = cm.HERE / "candidates" / spec.name
    priv = cm.PRIVATE / "candidates" / spec.name
    pub.mkdir(parents=True, exist_ok=True)
    priv.mkdir(parents=True, exist_ok=True)
    return {"dims": dims, "d": d, "spec": spec, "stack": stack, "control": control, "stages": stages, "workers": workers,
            "pub": pub, "priv": priv, "ct4": ct4}


def load(c):
    path = c["priv"] / "candidate_full.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def store(c, res):
    (c["priv"] / "candidate_full.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def pin_set(spec) -> dict:
    """Every pin the joint can be assembled with, by name: the three printed pins and the nominal metal pin."""
    out = {f"printed Ø{dia:g}": dia for dia in clevis_kit.printed_pins(spec)}
    out[f"metal Ø{spec.pin_diameter_mm:g}"] = spec.pin_diameter_mm
    return out


# --------------------------------------------------------------------------------------------------- polars, aero
def zone_tasks(c):
    d, spec = c["d"], c["spec"]
    cm.save_private(d.name, d)
    return [{"design": d.name, "anchors": [[r, s] for r, s in sb.zone_anchors(d, spec)]}]


def stage_polars(c, res):
    import section_polars
    tasks = c["priv"] / "tasks_zone.json"
    tasks.write_text(json.dumps(zone_tasks(c), indent=1), encoding="utf-8")
    section_polars.main(str(tasks), c["workers"])
    res["zone_anchors"] = [{"r_over_R": r / c["d"].planform.tip_radius_mm, "thickness_scale": s,
                            "thickness_ratio": sb.thickness_ratio(c["d"], r, s)} for r, s in sb.zone_anchors(c["d"], c["spec"])]


def schedules(c):
    d, spec = c["d"], c["spec"]
    geo = cm.source()[0]
    store_ = json.loads(cm.POLARS.read_text(encoding="utf-8"))
    families = sb.families_from_store(store_)
    base = cm.baseline_anchors(d, geo, aero=True)             # the rotor model's span (root cutout: ``common.AERO_ROOT``)
    zone = sb.zone_anchors(d, spec)
    z0, z1 = zone[0][0], zone[-1][0]
    if z0 < base[0][0]:
        raise SystemExit("the joint zone reaches inboard of the rotor model's span: its sections cannot be scheduled")
    merged = [a for a in base if a[0] < z0 - 1e-6] + zone + [a for a in base if a[0] > z1 + 1e-6]
    da = cm.aero_view(d)
    parent = sb.schedule(da, base, families, f"{d.name}:baseline")
    try:
        cand = sb.schedule(da, merged, families, f"{spec.name}:zone")
    except KeyError as exc:
        cand = str(exc)
    info = {}
    for r, s in zone:
        key = cm.airfoil_coordinate_sha256(sb.section_airfoil(d, r, s))
        f = next((f for k, f in store_["families"].items() if np.asarray(f["coordinates"]).shape == np.asarray(sb.section_airfoil(d, r, s).coordinates).shape
                  and np.abs(np.asarray(f["coordinates"]) - np.asarray(sb.section_airfoil(d, r, s).coordinates)).max() <= sb.SAME_SECTION_TOL), None)
        info[f"{r / d.planform.tip_radius_mm:.4f}R*t{s:.3f}"] = None if f is None else {"complete_cells": f["complete_cells"], "planned_cells": f["planned_cells"],
                                                                                         "key": key[:12]}
    return parent, cand, (z0, z1), info, store_


def bound_point(d, polars, thrust, speed, knuckle_mm, thickness_mm):
    """A sensitivity for what the section model leaves out at the knuckle (slot openings, gaps, pin head, clip, local
    three-dimensional flow), on the nonfolding parent: the knuckle's span (root block to wall radius) gives no thrust,
    so the rest of the blade makes the thrust up at a higher speed, and that span adds drag with an assumed coefficient
    on the knuckle's thickness. An allowance with an assumed number in it, not a proven upper bound. The speed is
    bracketed on a grid of usable points and bisected, fail-closed, as ``aero.rpm_for_thrust`` does."""
    D = d.planform.diameter_mm / 1000.0

    def rest(rpm):
        r = aero.run_point(d, polars, rpm, speed / (rpm / 60.0 * D), zone_mm=knuckle_mm)
        return (r, r["thrust_n"] - r["zone_thrust_n"]) if aero.usable(r) else (r, None)
    grid = [rest(x) for x in np.linspace(60.0 * speed / (fs.J_RANGE[1] * D), 60.0 * speed / (fs.J_RANGE[0] * D), fs.GRID)]
    ok = [(r, v) for r, v in grid if v is not None]
    pair = next(((a, b) for a, b in zip(ok, ok[1:]) if (a[1] - thrust) * (b[1] - thrust) <= 0), None)
    if pair is None:
        return {"status": "not covered", "reason": f"no usable bracket ({len(ok)}/{fs.GRID} grid points usable)"}
    (ra, va), (rb, vb) = pair
    for _ in range(40):
        rpm = 0.5 * (ra["rpm"] + rb["rpm"])
        r, v = rest(rpm)
        if v is None:
            return {"status": "not covered", "reason": f"midpoint {rpm:.0f} RPM not usable"}
        if abs(v - thrust) <= 1e-4 * thrust:
            break
        (ra, va), (rb, vb) = ((ra, va), (r, v)) if (va - thrust) * (v - thrust) <= 0 else ((r, v), (rb, vb))
    om = r["rpm"] * 2 * math.pi / 60.0
    r1, r2 = (x / 1000.0 for x in knuckle_mm)
    extra = d.planform.blade_count * 0.5 * aero.ATMOSPHERE["air_density_kg_m3"] * BLUFF_CD * thickness_mm / 1000.0 * om ** 3 * (r2 ** 4 - r1 ** 4) / 4.0
    return {"status": "ok", "rpm": r["rpm"], "knuckle_thrust_share": r["zone_thrust_n"] / r["thrust_n"], "power_w": r["power_w"] + extra,
            "torque_nm": (r["power_w"] + extra) / om, "added_drag_power_w": extra, "assumed_cd": BLUFF_CD, "knuckle_span_mm": list(knuckle_mm),
            "basis": "nonfolding parent's polars; the knuckle's span gives no thrust; that span adds drag with the assumed coefficient on the "
                     "knuckle's thickness at the local rotational speed. An allowance (assumed Cd), not a model and not a proven bound"}


def stage_aero(c, res):
    spec = c["spec"]
    d = cm.aero_view(c["d"])                                   # every rotor number below is on the model's span
    parent, cand, zone_mm, info, store_ = schedules(c)
    study = json.loads((cm.PRIVATE / "families_source.json").read_text(encoding="utf-8"))
    targets = study["targets"]
    knuckle = (spec.hinge_radius_mm - spec.wall_radius_mm - spec.root_length_mm, spec.hinge_radius_mm + spec.wall_radius_mm)
    rows = []
    for t in targets:
        row = {"speed_m_s": t["speed_m_s"], "thrust_n": t["thrust_n"], "template_13in_rpm": t["reference_rpm"]}
        p = aero.rpm_for_thrust(d, parent, t["thrust_n"], t["speed_m_s"], j_range=fs.J_RANGE, grid=fs.GRID, tol_n=1e-4)
        row["parent"] = fs.point(d, parent, p["rpm"], t["speed_m_s"]) if p["status"] == "ok" else p
        if isinstance(cand, str):
            row["candidate"] = {"status": "not covered", "reason": cand}
        else:
            q = aero.rpm_for_thrust(d, cand, t["thrust_n"], t["speed_m_s"], j_range=fs.J_RANGE, grid=fs.GRID, tol_n=1e-4)
            row["candidate"] = fs.point(d, cand, q["rpm"], t["speed_m_s"]) if q["status"] == "ok" else q
        if row["parent"]["status"] == "ok":
            row["bound"] = bound_point(d, parent, t["thrust_n"], t["speed_m_s"], knuckle, spec.thickness_mm)
            guess = row["parent"]["rpm"]
        else:
            guess = t["reference_rpm"] / c["dims"].scale
        row["hover_parent"] = fs.hover(d, parent, t["thrust_n"], guess)
        row["hover_candidate"] = {"status": "not covered", "reason": cand} if isinstance(cand, str) else fs.hover(d, cand, t["thrust_n"], guess)
        if row["parent"]["status"] == "ok" and row["candidate"]["status"] == "ok":
            row["candidate_over_parent"] = {k: row["candidate"][k] / row["parent"][k] for k in ("rpm", "power_w", "torque_nm")}
        rows.append(row)
        print(f"V {t['speed_m_s']:g}  T {t['thrust_n']:.2f} N  parent " + ("n/c" if row["parent"]["status"] != "ok" else
              f"{row['parent']['rpm']:.0f} rpm {row['parent']['power_w']:.1f} W {row['parent']['torque_nm']:.3f} N·m") + "  candidate " +
              ("n/c" if row["candidate"]["status"] != "ok" else f"{row['candidate']['rpm']:.0f} rpm {row['candidate']['power_w']:.1f} W"), flush=True)
    res["aero"] = {
        "scope": "parent: the nonfolding printable source blade of this size. candidate: the same blade with the joint zone's own "
                 "thickened sections (their own polars at their own Reynolds and Mach numbers). bound: an allowance, see its basis.",
        "not_modelled": ["slot openings at both edges", "axial, radial and face gaps", "pin head and clip", "recess beside the cheeks",
                         "three-dimensional flow between thick and thin sections", "sweep and rake in the strip model"],
        "span_r_over_R": [cm.AERO_ROOT, sb.OUTER_FRACTION],
        "root_cutout": "inboard of the span's start the blade gives no thrust and no torque in this model (sections outside the polars)",
        "zone_radius_mm": list(zone_mm), "zone_polar_families": info, "points": rows,
        "polar_settings": store_["settings"], "polar_file_sha256": cm.sha(cm.POLARS)}


# --------------------------------------------------------------------------------------------------- solids, loads
def section_props(d, r):
    """Area [mm²] and the smaller principal second moment [mm⁴] with its outer-fibre distance [mm] of the section at r."""
    s = cad.section_points(d, r)
    x, z = s[:, 0], s[:, 2]
    cr = x * np.roll(z, -1) - np.roll(x, -1) * z
    a = 0.5 * cr.sum()
    cx, cz = ((x + np.roll(x, -1)) * cr).sum() / (6 * a), ((z + np.roll(z, -1)) * cr).sum() / (6 * a)
    x, z = x - cx, z - cz
    cr = x * np.roll(z, -1) - np.roll(x, -1) * z
    ixx = ((z * z + z * np.roll(z, -1) + np.roll(z, -1) ** 2) * cr).sum() / 12.0
    izz = ((x * x + x * np.roll(x, -1) + np.roll(x, -1) ** 2) * cr).sum() / 12.0
    ixz = ((x * np.roll(z, -1) + 2 * x * z + 2 * np.roll(x, -1) * np.roll(z, -1) + np.roll(x, -1) * z) * cr).sum() / 24.0
    sgn = 1.0 if a > 0 else -1.0
    ixx, izz, ixz = sgn * ixx, sgn * izz, sgn * ixz
    th = 0.5 * math.atan2(-2 * ixz, ixx - izz)
    i_min = 0.5 * (ixx + izz) - math.hypot(0.5 * (ixx - izz), ixz)
    i_max = 0.5 * (ixx + izz) + math.hypot(0.5 * (ixx - izz), ixz)
    axis = np.array([math.cos(th), math.sin(th)]) if abs(ixx * math.cos(th) ** 2 + izz * math.sin(th) ** 2 - ixz * math.sin(2 * th) - i_min) < abs(i_max - i_min) / 2 else np.array([-math.sin(th), math.cos(th)])
    normal = np.array([-axis[1], axis[0]])
    return {"area_mm2": abs(a), "i_min_mm4": i_min, "i_max_mm4": i_max, "fibre_min_axis_mm": float(np.abs(np.column_stack([x, z]) @ normal).max()),
            "fibre_max_axis_mm": float(np.abs(np.column_stack([x, z]) @ axis).max())}


def root_check(c, joint, hw, rpm, row):
    """The blade root and the hub side, by hand: the whole blade's centrifugal force and the aerodynamic bending at
    the first blade station and at the inboard end of the joint's root block."""
    d, spec = c["d"], c["spec"]
    parts = [mass.printed(joint[k], d) for k in ("inner", "outer")] + [mass.printed(hw[k], d) for k in ("pin", "clip")]
    blade = mass.combine(parts)
    om = rpm * 2 * math.pi / 60.0
    nb = d.planform.blade_count
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    out = {"blade_mass_g": blade.mass_g, "blade_cg_radius_mm": float(np.hypot(blade.cg_mm[0], blade.cg_mm[1])), "stations": []}
    for label, r0 in (("first blade station (hub transition of the source)", d.planform.stations[0][0]),
                      ("inboard end of the joint's blend zone", spec.hinge_radius_mm - spec.wall_radius_mm - 2.0 - spec.zone_in_mm)):
        # mass outboard of r0: the solids' mass scaled by the strip masses (the joint and the hardware are all outboard of both stations)
        strip_all = clevis.strip_mass(d, d.planform.stations[0][0], d.planform.tip_radius_mm)
        strip_out = clevis.strip_mass(d, r0, d.planform.tip_radius_mm)
        m_out = blade.mass_g / 1000.0 - (strip_all["mass_kg"] - strip_out["mass_kg"])
        r_cg = (blade.mass_g / 1000.0 * out["blade_cg_radius_mm"] - (strip_all["S"][1] - strip_out["S"][1])) / m_out
        cf = m_out * om * om * r_cg / 1000.0
        els = [e for e in row["elements"] if e["r_mm"] >= r0]
        flap = math.fsum(e["dT_dr_n_per_m"] * e["width_mm"] / 1000.0 / nb * (e["r_mm"] - r0) for e in els)
        lag = math.fsum(e["dQ_dr_nm_per_m"] / (e["r_mm"] / 1000.0) * e["width_mm"] / 1000.0 / nb * (e["r_mm"] - r0) for e in els)
        sp = section_props(d, r0)
        sigma = cf / sp["area_mm2"] + flap * sp["fibre_min_axis_mm"] / sp["i_min_mm4"] + lag * sp["fibre_max_axis_mm"] / sp["i_max_mm4"]
        out["stations"].append({"where": label, "r_over_R": r0 / d.planform.tip_radius_mm, "centrifugal_force_n": cf,
                                "flap_moment_nmm": flap, "lag_moment_nmm": lag, "tension_mpa": cf / sp["area_mm2"],
                                "flap_bending_mpa": flap * sp["fibre_min_axis_mm"] / sp["i_min_mm4"],
                                "lag_bending_mpa": lag * sp["fibre_max_axis_mm"] / sp["i_max_mm4"], "combined_mpa": sigma,
                                "utilisation_in_plane": sf * sigma / mat["tensile_xy_mpa"], "utilisation_across_layers": sf * sigma / mat["tensile_z_mpa"]})
    out["note"] = ("rigid blade, no centrifugal stiffening, peak fibre stresses added as if they coincided (an upper hand value); spanwise "
                   "stress is in the layer plane for a blade printed on its edge or flat, and across the layers only if printed "
                   "standing: both ratios are given because no print orientation of a full blade is declared. The hub itself "
                   "(placeholder cylinder, no motor interface) is not assessed")
    return out


def file_area_mass(c) -> dict:
    """How much heavier the outer blade would be with the file's own section areas. The reconstruction's sections are
    thinner aft than the file's over the outer span (area ratio about 0.8 before the print change); mass, centrifugal
    force, seating moment and hinge couple of the outer blade scale with this ratio to first order."""
    geo = cm.source()[0]
    d, spec = c["d"], c["spec"]
    k = d.planform.tip_radius_mm / (sb.source_tip_m(geo) * 1000.0)
    r0, r1 = spec.hinge_radius_mm, d.planform.stations[-1][0]
    rows = [(s.station_m * 1000.0 * k, s.cross_section_m2 * 1e6 * k * k) for s in geo.stations if s.cross_section_m2 > 0]
    rs = np.linspace(r0, r1, 60)
    file_area = np.interp(rs, [r for r, _ in rows], [a for _, a in rows])
    mine = []
    for r in rs:
        p = cad.section_points(d, float(r))
        x, z = p[:, 0], p[:, 2]
        mine.append(abs(0.5 * float((x * np.roll(z, -1) - np.roll(x, -1) * z).sum())))
    ratio = float(np.trapezoid(file_area, rs) / np.trapezoid(np.array(mine), rs)) if hasattr(np, "trapezoid") else float(np.trapz(file_area, rs) / np.trapz(np.array(mine), rs))
    return {"outer_span_section_area_file_over_model": ratio, "span_mm": [float(r0), float(r1)],
            "reading": "ratio of the file's section areas to the printable model's over the outer blade's span (joint features not "
                       "included). Above 1: the real blade would be heavier and the centrifugal force, seating moment and hinge couple "
                       "larger by about this factor; the hand utilisations of the centrifugal case scale with it. Not applied to any "
                       "number in this record: stated so that the size of the uncertainty is known"}


SOLID_KEYS = ("mass", "surface", "frame", "mass_sensitivity", "loads", "strength", "root", "screening", "sweep", "rotor_reach", "rotor_sweep",
              "own_hardware", "folded_envelope_planform", "folded_envelope_solids", "play", "files", "print_fit", "specimen")


def identify(c, res):
    d, spec, dims = c["d"], c["spec"], c["dims"]
    res["identity"] = {"name": spec.name, "candidate_sha256": rf.identity(d, spec, dims), "joint_sha256": clevis.identity(d, spec),
                       "parent_design_sha256": d.identity, "parent": d.name, "control": c["control"],
                       "basis": "NACA2412 project template (regression branch)" if c["control"] else "source-derived printable blade"}
    res["dimensions"] = {"family": dims.family, "length_origin": dims.length_origin, "tip_radius_mm": dims.tip_radius_mm,
                         "diameter_mm": dims.diameter_mm, "hinge_radius_mm": dims.hinge_radius_mm, "hub_radius_mm": dims.hub_radius_mm,
                         "outer_span_mm": dims.outer_span_mm, "scale": dims.scale}
    res["spec"] = spec.__dict__ | {"thickness_mm": spec.thickness_mm}


def stage_solids(c, res):
    d, spec, dims = c["d"], c["spec"], c["dims"]
    identify(c, res)
    joint = clevis.build(d, spec)
    hw = clevis_kit.hardware_posed(joint)
    b3d = cad._b3d()
    fr = joint["meta"]["frame"]
    P = np.array(fr["P"])
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    inner, outer, hub = (mass.printed(joint[k], d) for k in ("inner", "outer", "hub"))
    pin, clip = mass.printed(hw["pin"], d), mass.printed(hw["clip"], d)
    rotor = mass.combine([inner, outer, hub, pin, clip] + [mass.printed(turn(joint[k]), d) for k in ("inner", "outer")]
                         + [mass.printed(turn(hw[k]), d) for k in ("pin", "clip")])
    res["mass"] = {"inner_g": inner.mass_g, "outer_g": outer.mass_g, "hub_g": hub.mass_g, "printed_pin_g": pin.mass_g, "clip_g": clip.mass_g,
                   "outer_cg_mm": list(outer.cg_mm), "rotor_g": rotor.mass_g, "rotor_cg_mm": list(rotor.cg_mm),
                   "rotor_polar_inertia_kg_m2": float(rotor.inertia_about((0.0, 0.0, 0.0))[2, 2]) * 1e-9,
                   "outer_inertia_about_pin_axis_g_mm2": float(np.array(fr["n"]) @ outer.inertia_about(P) @ np.array(fr["n"])),
                   "method": outer.method, "note": "two blades, placeholder hub, two printed pins and clips; design mass model, no print"}
    res["surface"] = clevis.surface_report(d, spec)
    if not c["control"]:
        res["mass_sensitivity"] = file_area_mass(c)
    res["frame"] = {"tilt_deg": fr["tilt_deg"], "to_le_mm": fr["to_le_mm"], "to_te_mm": fr["to_te_mm"],
                    "blade_thickness_at_pin_mm": fr["blade_thickness_at_pin_mm"], "chord_mm": fr["chord_mm"]}
    # ---- the load point: the candidate's own equal-thrust speed where its sections are covered, else the parent's
    k = next(i for i, p in enumerate(res.get("aero", {}).get("points", [])) if (p["speed_m_s"], p["template_13in_rpm"]) == fs.SCREEN_AT) if not c["control"] else None
    cases, load_points = {}, {}
    if c["control"]:
        study = json.loads((cm.P13 / "full_rotor_20261202/families.json").read_text(encoding="utf-8"))
        parent = next(p for p in study["parents"] if abs(p["tip_radius_mm"] - dims.tip_radius_mm) < 1e-6)
        eq = next(r for r in parent["equal_thrust"] if r["speed_m_s"] == fs.SCREEN_AT[0] and r.get("reference_rpm") == fs.SCREEN_AT[1])
        load_points["parent reference speed (template study)"] = (eq["rpm"], None)
    else:
        pt = res["aero"]["points"][k]
        parent, cand, _, _, _ = schedules(c)
        for name, key, pol in (("candidate's own speed", "candidate", cand), ("parent reference speed", "parent", parent)):
            if pt[key]["status"] == "ok" and not isinstance(pol, str):
                row = aero.run_point(cm.aero_view(d), pol, pt[key]["rpm"], fs.SCREEN_AT[0] / (pt[key]["rpm"] / 60.0 * d.planform.diameter_mm / 1000.0))
                load_points[name] = (pt[key]["rpm"], (pol, row))
        if pt.get("bound", {}).get("status") == "ok" and not isinstance(parent, str):
            # the allowance's own speed with an aerodynamic row solved at that speed (parent polars): one coherent load case.
            # If that state is outside the polar data the row is centrifugal only, and says so by having no aero block.
            rb = pt["bound"]["rpm"]
            row = aero.run_point(cm.aero_view(d), parent, rb, fs.SCREEN_AT[0] / (rb / 60.0 * d.planform.diameter_mm / 1000.0))
            load_points["allowance speed (knuckle span without thrust, Cd 1)"] = (rb, (parent, row) if aero.usable(row) else None)
    res["loads"], res["strength"], res["root"] = {}, {}, {}
    for name, (rpm, a) in load_points.items():
        entry = {"rpm": rpm, "centrifugal": clevis.loads(joint, rpm)}
        if a is not None:
            pol, row = a
            ar = rf.outer_aero_resultant(d, pol, row, P, spec.hinge_radius_mm + spec.wall_radius_mm)
            entry["aero_resultant"] = ar
            entry["with_aero"] = clevis.loads(joint, rpm, aero_force_n=ar["force_n"], aero_moment_nmm=ar["moment_about_point_nmm"])
            # what the earlier lumped call applied: both forces at the thrust radius on the span line through the pin height
            lumped = np.cross(np.array([0.0, ar["thrust_radius_mm"], P[2]]) - P, np.array(ar["force_n"]))
            entry["lumped_moment_about_pin_nmm"] = lumped.tolist()
            entry["moment_dropped_by_lumping_nmm"] = (np.array(ar["moment_about_point_nmm"]) - lumped).tolist()
            res["root"][name] = root_check(c, joint, hw, rpm, row)
        for case in ("centrifugal", "with_aero"):
            if case in entry:
                ld = entry[case]
                ld["friction_moment_nmm"] = rf.PIN_FRICTION * ld["pin_force_inplane_n"] * spec.pin_diameter_mm / 2.0
                ld["seating_over_friction"] = ld["seating_moment_nmm"] / ld["friction_moment_nmm"] if ld["friction_moment_nmm"] else None
        res["loads"][name] = entry
        res["strength"][name] = hand_rows(joint, entry)
    if not res["strength"]:
        raise SystemExit(f"{spec.name}: no load point is covered by the polar data: no load, no hand row (nothing is assumed)")
    main = next(iter(res["strength"]))
    res["screening"] = screening(res["strength"][main], main)
    print(f"{spec.name}: rotor {rotor.mass_g:.1f} g, outer {outer.mass_g:.2f} g; " + "; ".join(
        f"{n}: {e['rpm']:.0f} rpm CF {e['centrifugal']['cf_force_n']:.1f} N" for n, e in res["loads"].items()), flush=True)
    print("screening", json.dumps(res["screening"], default=float)[:400], flush=True)
    return joint, hw


def hand_rows(joint, entry):
    """Hand rows at one load point, for the metal pin (``clevis.strength``) and for each printed pin (bending and
    double shear across the layers of an upright-printed pin). The printed pin's shear is set against the across-layer
    tensile value, as the issued kits' step checks do: no interlayer shear allowable is declared, so that row is a
    comparison value and the bending row is the one to read."""
    d, spec = joint["design"], joint["spec"]
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    out = {}
    for case in ("centrifugal", "with_aero"):
        if case not in entry:
            continue
        ld = entry[case]
        if not ld["seated"]:                                   # nothing balances the moment about the pin axis: no hand row is formed
            out[case] = []
            continue
        rows = [{"key": r["key"], "label": r["label"], "stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"],
                 "utilisation_with_safety_factor": sf * r["stress_mpa"] / r["allowable_mpa"], "pin": "metal"} for r in clevis.strength(joint, ld)]
        arm = spec.cheek_mm / 2.0 + spec.axial_gap_mm + spec.tongue_mm / 4.0
        Pn, C = ld["pin_force_inplane_n"], ld["pin_couple_nmm"]
        for dia in clevis_kit.printed_pins(spec):
            bend = 32.0 * ((Pn / 2.0) * arm + C / 2.0) / (math.pi * dia ** 3)
            shear = (Pn / 2.0 + C / (spec.tongue_mm + 2.0 * spec.axial_gap_mm + spec.cheek_mm)) / (math.pi * dia * dia / 4.0)
            for key, s in ((f"printed_pin_bending_{dia:g}", bend), (f"printed_pin_shear_{dia:g}", shear)):
                rows.append({"key": key, "label": key, "stress_mpa": s, "allowable_mpa": mat["tensile_z_mpa"],
                             "utilisation_with_safety_factor": sf * s / mat["tensile_z_mpa"], "pin": f"printed Ø{dia:g}"})
        out[case] = rows
    return out


COUPLE_ROWS = {"bearing_cheeks": "through the pin (force pair on the cheek holes)", "cheek_root": "by face contact (a cheek bent from its root)"}


def screening(strength, name):
    """The governing hand rows, stated as utilisations at the load point.

    The hinge couple (thrust bending, and on this blade the centrifugal force acting below the hinge plane) has two
    possible paths, and ``clevis.strength`` charges it in full to each: the pin path sits in the cheek-bearing row,
    the face-contact path in the cheek-root row. Which path a joint takes is a contact question the hand rows cannot
    answer, so the governing row is taken with the **higher** of the two and both are reported. A utilisation u under
    centrifugal load alone corresponds to a load factor 1/u and a speed ratio 1/sqrt(u): neither is a verified
    reserve. An unseated case has no hand rows and is recorded as such."""
    out = {"load_point": name}
    for case, rows in strength.items():
        if not rows:
            out[case] = {"status": "unseated: nothing balances the moment about the pin axis, no hand row is formed"}
            continue
        metal = {r["key"]: r["utilisation_with_safety_factor"] for r in rows if r["pin"] == "metal"}
        paths = {k: metal[k] for k in COUPLE_ROWS}
        carried = max(paths, key=paths.get)
        used = {k: v for k, v in metal.items() if k not in COUPLE_ROWS or k == carried}
        worst_m = max(used, key=used.get)
        bodies = {k: v for k, v in used.items() if not k.startswith("pin_")}
        worst_body = max(bodies, key=bodies.get)
        worst_p = max((r for r in rows if r["pin"] != "metal"), key=lambda r: r["utilisation_with_safety_factor"])
        out[case] = {"printed_bodies": {"row": worst_body, "utilisation": bodies[worst_body]},
                     "metal_pin_joint": {"row": worst_m, "utilisation": used[worst_m]},
                     "printed_pin": {"row": worst_p["key"], "utilisation": worst_p["utilisation_with_safety_factor"]},
                     "couple_paths": {k: {"utilisation": v, "path": COUPLE_ROWS[k]} for k, v in paths.items()},
                     "couple_path_charged": carried}
        u = used[worst_m]
        if case == "centrifugal" and u > 0:
            out[case]["load_factor_to_hand_limit"] = 1.0 / u
            out[case]["speed_ratio_to_hand_limit"] = 1.0 / math.sqrt(u)
    out["basis"] = ("hand rows with exploratory allowables and the design's safety factor at the named load point; the hinge couple is "
                    "charged to the higher of its two paths (both listed); a centrifugal load grows with the speed squared, so a speed "
                    "ratio r is a load factor r²; no row here is a verified reserve")
    return out


# --------------------------------------------------------------------------------------------------- fold, play
def _contact_job(job):
    which, a, bodies = job
    j = G[which]
    return a, [clevis.contact(clevis.outer_at(j, a), G[b] if isinstance(b, str) else b, G[which + "_v"]) for b in bodies]


def parallel_sweep(which, workers, others=(), step=1.0):
    j = G[which]
    names = ["inner"] + [n for n, _ in others]
    for n, s in others:
        G[f"body:{n}"] = s
    G["inner:" + which] = j["inner"]
    jobs = [(which, a, ["inner:" + which] + [f"body:{n}" for n, _ in others]) for a in clevis.sweep_angles(j, step)]
    with Pool(workers) as pool:
        pre = dict(pool.map(_contact_job, jobs, chunksize=1))
    sw = clevis.sweep(j, step_deg=step, others=tuple(others), precomputed=pre)
    assert sw["names"] == names
    return sw


def stage_reach(c, res, joint, hw):
    """The reach test against the rest of the rotor (no sweep): loosest printed pin, tilt bounded from the faces."""
    turn = lambda s: s.rotate(cad._b3d().Axis.Z, 180.0)          # noqa: E731
    fixed = (("hub", joint["hub"]), ("opposite inner blade", turn(joint["inner"])), ("opposite pin", turn(hw["pin"])),
             ("opposite clip", turn(hw["clip"])))
    res["rotor_reach"] = motion.rotor_reach(joint, fixed, min(clevis_kit.printed_pins(c["spec"])))
    return res["rotor_reach"]


def stage_fold(c, res, joint, hw):
    d, spec = c["d"], c["spec"]
    b3d = cad._b3d()
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    G.update(full=joint, full_v=clevis.volume(joint["outer"]))
    sw = parallel_sweep("full", c["workers"])
    res["sweep"] = {k: v for k, v in sw.items() if k != "rows"} | {"bodies": "the blade's own inner body; full blades", "rows": sw["rows"]}
    mid = clevis_kit.printed_pins(spec)[1]
    fixed = (("hub", joint["hub"]), ("opposite inner blade", turn(joint["inner"])), ("opposite pin", turn(hw["pin"])),
             ("opposite clip", turn(hw["clip"])))
    reach = stage_reach(c, res, joint, hw)
    if reach["within_reach"]:
        near = tuple((n, s) for n, s in fixed if n in reach["within_reach"])
        if "opposite outer blade" in reach["within_reach"]:
            near += (("opposite outer blade (open)", turn(joint["outer"])),)
        rs = parallel_sweep("full", c["workers"], others=near)
        res["rotor_sweep"] = {"names": rs["names"], "rows": rs["rows"], "failed_poses_deg": rs["failed_poses_deg"], "clear_to_deg": rs["clear_to_deg"],
                              "note": "bodies within reach, solved at 1 deg. When the opposite outer blade is within reach it is checked "
                                      "in its open pose only: both blades folded, at equal or unequal angles, is unresolved"}
    # the own pin head and clip: axisymmetric about the fold axis; the outer body has no material beside them
    disc = clevis._w(b3d.Pos(0.0, 0.0, -clevis.BIG) * b3d.Solid.make_cylinder(0.5 * clevis_kit.pin_hardware(spec).head_diameter_mm + 3.0, 2 * clevis.BIG)).Moved(joint["meta"]["location"].wrapped)
    try:                                                         # one piece: the tongue's tab around the hole
        v = motion._vertices(clevis._solid(clevis._bool("&", joint["outer"], disc), "outer body near the fold axis"), 0.05)
    except (RuntimeError, AttributeError, clevis.KernelFailure):
        v = np.zeros((0, 3))                                     # unresolved: reported as not shown clear
    w = (v - np.array(joint["meta"]["frame"]["P"])) @ np.array(joint["meta"]["frame"]["n"]) if len(v) else np.zeros(0)
    res["own_hardware"] = {"outer_body_height_near_axis_mm": [float(w.min()), float(w.max())] if len(w) else None,
                           "cheek_outer_faces_mm": [-0.5 * spec.thickness_mm, 0.5 * spec.thickness_mm],
                           "clear": bool(len(w) and w.min() > -0.5 * spec.thickness_mm and w.max() < 0.5 * spec.thickness_mm),
                           "basis": "within the head radius + 3 mm of the fold axis the outer body lies between the cheeks' outer faces at "
                                    "every fold angle (the region is a cylinder about the fold axis), and the head and clip lie outside "
                                    "them; the pin shank's fit in the tongue hole is the play stage's"}
    res["folded_envelope_planform"] = clevis.folded_envelope(d, spec, sw["clear_to_deg"])
    # the folded rotor's box from the solids, at the end of the checked range
    folded = clevis.outer_at(joint, spec.fold * sw["clear_to_deg"])
    boxes = [s.bounding_box() for s in (joint["inner"], folded, joint["hub"], turn(joint["inner"]), turn(folded))]
    lo = np.min([[b.min.X, b.min.Y, b.min.Z] for b in boxes], axis=0)
    hi = np.max([[b.max.X, b.max.Y, b.max.Z] for b in boxes], axis=0)
    res["folded_envelope_solids"] = {"fold_deg": sw["clear_to_deg"], "length_mm": float(hi[1] - lo[1]), "width_mm": float(hi[0] - lo[0]),
                                     "height_mm": float(hi[2] - lo[2]), "deployed_diameter_mm": d.planform.diameter_mm,
                                     "length_over_deployed": float(hi[1] - lo[1]) / d.planform.diameter_mm}
    print(f"fold clear to {sw['clear_to_deg']:.2f} deg (law {sw['law_travel_deg']:.1f}), stop engages {sw['stop_engages']}, failed {sw['failed_poses_deg']}; "
          f"reach {reach['reach_mm']:.1f} mm, within reach: {reach['within_reach']}; folded length {res['folded_envelope_solids']['length_mm']:.0f} mm", flush=True)
    return mid


def _reach_job(job):
    name, pose, angle = job
    return name, angle, motion.reachable_fraction(G["stub"], pose, angle)


def _follow_job(job):
    name, pose, angles, contact_deg = job
    return name, motion.follow(G["stub"], pose, angles, (("pin", G["stub_pin"]),), contact_deg=contact_deg)


def _old_job(job):
    name, pose = job
    stub = G["stub"]
    o = clevis.outer_played(stub, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"])
    out = {}
    for bn in ("inner", "pin", "clip"):
        b = stub["inner"] if bn == "inner" else G["stub_hw"][bn]
        v = clevis.contact(o, b, G["stub_v"])
        if v is None or v > clevis.OVERLAP_MM3:
            where = None if v is None else motion.locate(stub, o, b)
            out[bn] = {"overlap_mm3": v, "contact": motion.classify(stub, bn, where), "at_radius_psi_w": None if where is None else [float(x) for x in where]}
    return name, out


def stage_play(c, res):
    d, spec = c["d"], c["spec"]
    clear_to = res["sweep"]["clear_to_deg"]
    stub = clevis.build(d, spec, stub_mm=STUB_MM)
    G.update(stub=stub, stub_v=clevis.volume(stub["outer"]), stub_hw=clevis_kit.hardware_posed(stub))
    pins = pin_set(spec)
    loose = min(pins.values())
    play = {"fits": {n: motion.pin_fit(spec, dia) for n, dia in pins.items()},
            "stub_mm": list(STUB_MM), "stub_tab_cut_to": stub["meta"]["tab_cut_to"],
            "note": "solid checks on the short joint (the specimen's stubs): the joint's interior and the blade edges that close the "
                    "fold; the full blades are covered nominally by the fold stage. stub_tab_cut_to: the loft the tongue's tab and stop "
                    "tail were cut to (the outer loft when the kernel lost their union with the body on the inner loft's skin)"}
    ssw = parallel_sweep("stub", c["workers"])
    play["stub_sweep"] = {k: v for k, v in ssw.items() if k != "rows"}
    play["stub_matches_full_blades"] = abs(ssw["clear_to_deg"] - clear_to) <= 0.5
    end = min(clear_to, ssw["clear_to_deg"])
    poses = motion.played_poses(stub, loose)
    inplane = {k: v for k, v in poses.items() if k.startswith("in-plane") and "," not in k}
    # ---- how much of the loosest pin's float the solids allow, by direction, at the open pose, mid fold and near the end
    jobs = [(k, v, a) for a in (0.0, motion.OPEN_OFFSET_DEG, round(0.5 * end), max(end - 2.0, 0.0)) for k, v in inplane.items()]
    with Pool(c["workers"]) as pool:
        got = pool.map(_reach_job, jobs, chunksize=1)
    c_loose = play["fits"][next(n for n, dia in pins.items() if dia == loose)]["tongue_in_plane_float_mm"]
    reach = {}
    for name, angle, r in got:
        reach.setdefault(f"{angle:g}", {})[name] = {**r, "reachable_mm": r["fraction"] * motion.FRACTION * c_loose}
    play["in_plane_reach"] = {"pin": f"Ø{loose:g} (the loosest: the inner body's limit does not depend on the pin)", "by_fold_deg": reach,
                              "per_pin_mm": {n: {a: {k: min(motion.FRACTION * f["tongue_in_plane_float_mm"], v["reachable_mm"]) for k, v in rows.items()}
                                                 for a, rows in reach.items()} for n, f in play["fits"].items()}}
    # ---- the seated open angle with the pin's float taken up outboard (the centrifugal pull): the stop flank is a radial
    # line, so a float s moves it by s·n̂ and the blade seats turned by asin(that / wall radius)
    fr, psi = stub["meta"]["frame"], math.radians(stub["meta"]["stop_tail_psi_deg"] - spec.fold * spec.tail_half_angle_deg)
    normal = spec.fold * np.array([-math.sin(psi), math.cos(psi)])          # into the tail from its stop flank
    pull = np.array([0.0, 1.0])                                             # outboard along the span in the hinge frame
    play["seated_angle_shift_deg"] = {n: math.degrees(math.asin(max(0.0, -f["tongue_in_plane_float_mm"] * float(pull @ normal)) / spec.wall_radius_mm))
                                      for n, f in play["fits"].items()}
    play["seated_angle_note"] = ("pulled outboard by its float, the tail's stop flank moves into its wall, so the blade seats turned "
                                 "forward by this angle (geometry of the nominal flank; it is a lead-lag offset of the deployed blade "
                                 "that depends on the pin fitted, not a clearance)")
    # ---- combined poses followed through the fold: each sampled face-bounded state alone and with the loosest pin's float
    # in eight directions, the pin moved with the pose. The seated pose, the fold at the sampled angles, the nominal
    # fold's first blocked pose. Bounded: 81 poses; each the seated state, one state per angle, and at most two start
    # searches and three reductions of the float, of six states each
    combos = motion.combined_poses(stub, loose)
    angles = motion.fold_angles(end, coarse_deg=15.0, first_deg=motion.OPEN_OFFSET_DEG)
    contact_deg = None if ssw["first_contact_deg"] is None else min(ssw["first_contact_deg"], end + 0.25)
    G.update(stub_pin=motion.pin_shank(stub, loose))
    done = {}
    with Pool(c["workers"]) as pool:                              # a long step: one line per pose as it ends
        for k, p in pool.imap_unordered(_follow_job, [(k, v, angles, contact_deg) for k, v in combos.items()], chunksize=1):
            done[k] = p
            print(f"  pose {len(done)}/{len(combos)} {k}: clear to {p['clear_to_deg']}", flush=True)
    rows = {k: done[k] for k in combos}
    travel = motion.combined_travel(rows, angles, contact_deg)
    keys = ("fold_deg", "clear", "body", "contact", "reading", "overlap_mm3", "at_radius_psi_w", "blocked_without_float", "note")
    brief = lambda st: None if st is None else {k: st[k] for k in keys if k in st}   # noqa: E731
    blocked = {k: {"blocked_at_deg": [rows[k]["first_blocked"]["fold_deg"]], "unresolved_at_deg": rows[k]["unresolved_at_deg"],
                   "contact": rows[k]["first_blocked"]["contact"], "reading": rows[k]["first_blocked"]["reading"]}
               for k in travel["blocked_before_nominal_contact"]}
    play["in_plane_directions_not_followed"] = sorted(k for k, p in rows.items() if p["followed_from_deg"] is None)
    play["path"] = {"poses": {k: {"pose": p.get("pose_followed", p["pose"]), "seated_open": brief(p["seated_open"]), "in_plane_fraction": p["in_plane_fraction"],
                                  "start_limit": brief(p["start_limit"]), "followed_from_deg": p["followed_from_deg"],
                                  "float_left": p["float_left"], "in_plane_fraction_end": p.get("in_plane_fraction_end"),
                                  "angles_deg": [r[0] for r in p["rows"]], "overlap_mm3": [r[1] for r in p["rows"]],
                                  "pin_overlap_mm3": [r[2] for r in p["rows"]], "clear_to_deg": p["clear_to_deg"],
                                  "unresolved_at_deg": p["unresolved_at_deg"],
                                  "first_blocked": brief(p["first_blocked"])} for k, p in rows.items()},
                    "blocked": blocked, "angles_deg": angles, "first_pose_deg": motion.OPEN_OFFSET_DEG, "nominal_contact_deg": contact_deg,
                    "bodies": ["inner", f"pin shank Ø{loose:g} (moved by half of the pose's float, turned with the fold)"],
                    "note": "sampled states, not a proof. Each pose: the seated open pose with the whole pose (a contact there is the "
                            "seated joint limiting its own play, named and read); then the pose with the part of its in-plane float "
                            "that is clear 0.25 deg off the stop (bisected in 4 steps; found at the next angle when the seated stop "
                            "leaves under 5 %), at each later angle. Where a wall of the joint leaves less float at an angle, the float "
                            "is reduced to what is clear there and kept at that (float_left: angle, fraction, the contact that took the "
                            "rest; at most 3 times); the path ends at the first state that stays blocked. The float is applied before "
                            "the fold, so its direction turns with the blade. Face-bounded parts are 95 % of the axial gap over the "
                            "tongue's footprint; the float is 95 % of the named pin's diametral clearance. A place is the centre of "
                            "the whole overlap, which can lie between two contacts"}
    play["played_travel"] = {**travel, "nominal_clear_to_deg": clear_to, "pin": f"Ø{loose:g} (the loosest of the named pins)",
                             "sampling": "poses: nine face-bounded states (nominal, axial float, rocking about each axis, the two all-sign "
                                         "corners), each alone and with the loosest pin's in-plane float in eight directions (81), the "
                                         "float at the largest fraction the solids leave clear along the fold. Angles: 15 deg apart "
                                         "up to 6 deg before the end, then 1 deg, then the nominal fold's first blocked pose. Tighter pins "
                                         "are not solved separately: their poses are these with a shorter float. A fold with play at "
                                         "these sampled states, not a proof for every pose and angle; rigid bodies, nominal geometry"}
    # ---- the earlier record's pose set, body by body, at the open pose: fixed pin at the hole centre, nominal clearance
    if c["control"]:
        old = clevis.admissible_play(stub)
        with Pool(c["workers"]) as pool:
            cls = dict(pool.map(_old_job, list(old.items()), chunksize=1))
        hit = {k: v for k, v in cls.items() if v}
        kinds = {}
        for name, v in hit.items():
            for b in v.values():
                kind = b["contact"]
                if kind == "stop tail on its wall":              # only the stop gets the two readings; any other contact keeps its name
                    sliver = b["overlap_mm3"] is not None and b["overlap_mm3"] < 0.05
                    kind += (": sliver under 0.05 mm³ at the zero-gap seating face (a rocked tongue on its seated stop)" if sliver
                             else ": an in-plane float pushed into the seated stop (not reachable without turning the blade)")
                kinds[kind] = kinds.get(kind, 0) + 1
        play["earlier_pose_set_at_open_pose"] = {
            "poses": len(old), "overlapping": len(hit), "by_pose": hit, "by_contact": kinds,
            "bodies_touched": sorted({bn for v in hit.values() for bn in v}),
            "pin_modelled": f"printed Ø{clevis_kit.printed_pins(spec)[1]:g} fixed at the hole centre", "float_applied_mm": spec.hole_clearance_mm,
            "reading": "an in-plane float of the nominal metal-pin clearance was applied with the printed pin held at the hole centre "
                       "and the blade seated on its stop; each overlap is classified above by the body and the place it touches"}
    res["play"] = play
    print(f"play: stub clear to {ssw['clear_to_deg']:.2f} (full {clear_to:.2f}); played travel {travel['min_deg']} ({travel['limiting_pose']}); "
          f"{travel['poses']} poses, {travel['states_solved']} states, unresolved {travel['unresolved']}; "
          f"open-pose reach {json.dumps({k: round(v['reachable_mm'], 2) for k, v in reach['0'].items()})}; blocked poses {list(blocked)}", flush=True)


# --------------------------------------------------------------------------------------------------- export, records
ROUND = {"mass_sensitivity": 3, "mass": 2, "loads": 2, "strength": 3, "screening": 3, "root": 2, "sweep": 2, "play": 3, "rotor_reach": 1, "aero": 3,
         "folded_envelope_solids": 1, "folded_envelope_planform": 1, "own_hardware": 2, "dimensions": 3, "identity": None, "zone_anchors": 3}
PRIVATE_KEYS = ("frame", "spec", "surface", "zone_anchors", "root")           # station-level geometry of the source blade


def rounded(x, nd):
    if isinstance(x, float):
        if nd is None or not math.isfinite(x):
            return x
        return round(x, nd) if (x == 0.0 or abs(x) >= 10.0 ** (1 - nd)) else float(f"{x:.3g}")     # a small number keeps three figures
    if isinstance(x, dict):
        return {k: rounded(v, nd) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v, nd) for v in x]
    return x


def public(c, res):
    out = {"kind": "pyfoldable.prototype.real_profile_candidate/1", "physical_qualification": False,
           "note": "rounded. For a source-derived blade the full record is private; left out here: chord, twist and section thickness, "
                   "the zone's section list, section stresses from which an area follows. Kept: masses, centres of mass, loads, "
                   "utilisations, the knuckle's own dimensions, motion and envelope"}
    for k, v in res.items():
        if k in PRIVATE_KEYS and not c["control"]:
            continue
        out[k] = rounded(v, ROUND.get(k, 3))
    if not c["control"] and "aero" in out:
        fams = out["aero"].get("zone_polar_families") or {}
        out["aero"]["zone_polar_families"] = [None if v is None else {k_: v[k_] for k_ in ("complete_cells", "planned_cells")} for v in fams.values()]
    if not c["control"] and "root" in res:
        out["root"] = {lp: {"blade_mass_g": round(r["blade_mass_g"], 2), "note": r["note"],
                            "stations": [{k_: (round(x[k_], 2) if isinstance(x[k_], float) else x[k_]) for k_ in
                                          ("where", "centrifugal_force_n", "flap_moment_nmm", "lag_moment_nmm", "combined_mpa",
                                           "utilisation_in_plane", "utilisation_across_layers")} for x in r["stations"]]}
                       for lp, r in res["root"].items()}
    if not c["control"] and "surface" in res:
        s = res["surface"]
        out["surface"] = {"skin": s["skin"], "smooth_deviation_mm": round(s["smooth_deviation_mm"], 2), "max_thickness_ratio": round(s["max_thickness_ratio"], 2),
                          "affected_span_mm": round(s["affected_span_mm"], 0), "thickness_at_pin_mm": s["thickness_at_pin_mm"],
                          "baseline": "the printable source blade of the same size (its own thickness at the pin; private)", "note": s["note"]}
        out["spec"] = {k: res["spec"][k] for k in ("name", "pin_diameter_mm", "hole_clearance_mm", "tongue_mm", "cheek_mm", "axial_gap_mm", "radial_gap_mm",
                                                   "thickness_mm", "lap_radius_mm", "tab_radius_mm", "tail_reach_mm", "tail_half_angle_deg", "fold", "skin")}
    if "sweep" in out:
        out["sweep"] = {k: v for k, v in out["sweep"].items() if k != "rows"}
    return out if c["control"] else withhold(out)


# Lengths that scale with the source blade's chord at the hinge, at any depth of a source-derived candidate's public record: the joint's
# radii and levers, the spans of its zone and knuckle (the knuckle's outer end is the packed rotor's radius), a blade part's extent
CHORD_SCALED = ("lap_radius_mm", "tab_radius_mm", "tail_reach_mm", "stop_contact_radius_mm", "stop_lever_mm", "tab_lever_mm", "zone_radius_mm",
                "knuckle_span_mm", "from_radius_mm", "affected_span_mm", "longest_mm", "print_pose_size_mm",
                # the folding blade's reach is its farthest point from the pin: with the published outer span, the outer part's chordwise
                # extent. A margin, or a ratio of margin to reach, beside the published distance of the hub gives the reach back
                "reach_mm", "margin_mm", "distance_from_pin_point_mm",
                # the place of the bite's rounded root: a point on the lap circle
                "apex_mm",
                # the knuckle's thickness is published: its ratio to the chord is the chord, and the deviation each side is the source
                # blade's own thickness at the pin
                "max_thickness_ratio", "smooth_deviation_mm", "affected_span_fraction")
ENVELOPES = ("folded_envelope_planform", "folded_envelope_solids")


def drop_private(x):
    """Every ``CHORD_SCALED`` key out of a public record, at any depth, in place (also used by the seat record's motion tool)."""
    if isinstance(x, dict):
        for k in [k for k in x if k in CHORD_SCALED]:
            del x[k]
        for v in x.values():
            drop_private(v)
    elif isinstance(x, list):
        for v in x:
            drop_private(v)
    return x


def withhold(out: dict) -> dict:
    """The public record of a source-derived candidate without the packed envelope and the chord-scaled lengths (in place).

    The packed length is twice the hinge radius plus the joint's wall radius, and the lap and wall radii are published fractions of
    the chord (the ``r73`` of a name): each of these values gives the chord at the hinge back, and so does a ratio of the packed
    length to the diameter. The private ``candidate_full.json`` keeps them. The same function made the committed records' public
    form on 2026-12-08 (``joint_continuity_20261208/PRIVACY_AUDIT.md``)."""
    drop_private(out)
    for k in ENVELOPES:
        if k in out:
            out[k] = {x: out[k][x] for x in ("fold_deg", "deployed_diameter_mm") if x in out[k]}
    out["note"] = out["note"].replace(", motion and envelope", " and motion. Not kept since 2026-12-08: see `withheld`")
    out["withheld"] = {"keys": [f"{k}.*" for k in ENVELOPES] + [f"{k} (at any depth)" for k in CHORD_SCALED],
                       "reason": "the packed envelope, the joint's radii and levers and a blade part's extent scale with the source blade's chord at the hinge "
                                 "and give it back (packed length = twice hinge radius plus wall radius; lap and wall radius are published fractions of the chord)",
                       "full_record": "candidate_full.json in the owner's private engineering package (not committed)"}
    return out


def stage_export(c, res, joint, hw):
    d, spec, dims = c["d"], c["spec"], c["dims"]
    b3d = cad._b3d()
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    clear_to = res["sweep"]["clear_to_deg"] if "sweep" in res else 0.0
    out_dir = (cm.HERE / "candidates" / spec.name if c["control"] else c["priv"]) / "step"
    out_dir.mkdir(parents=True, exist_ok=True)
    asm = b3d.Compound([joint["inner"], joint["outer"], joint["hub"], hw["pin"], hw["clip"], turn(joint["inner"]), turn(joint["outer"]),
                        turn(hw["pin"]), turn(hw["clip"])])
    folded = clevis.outer_at(joint, spec.fold * clear_to)
    asm_f = b3d.Compound([joint["inner"], folded, joint["hub"], hw["pin"], hw["clip"], turn(joint["inner"]), turn(folded), turn(hw["pin"]),
                          turn(hw["clip"])])
    files = {}
    for name, shape in {"ic_kanat": joint["inner"], "dis_kanat": joint["outer"], "gobek": joint["hub"], "pim": hw["pin"], "klips": hw["clip"],
                        "rotor_acik": asm, "rotor_katli": asm_f}.items():
        path = out_dir / f"{name}.step"
        b3d.export_step(shape, str(path))
        files[f"step/{name}.step"] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    res["files"] = {"where": "candidates/<name>/step (not committed: large)" if c["control"] else "outputs/private/source/candidates/<name>/step (private)",
                    "files": files}
    bed = d.print_model.bed_mm
    boxes = {}
    for k in ("inner", "outer", "hub"):
        bb = joint[k].bounding_box()
        size = sorted((bb.size.X, bb.size.Y, bb.size.Z), reverse=True)
        boxes[k] = {"longest_mm": size[0], "fits_axis_with_brim": size[0] + 2 * fs.BRIM_MM <= bed[0],
                    "fits_diagonal_with_brim": size[0] + 2 * fs.BRIM_MM <= math.hypot(bed[0], bed[1]) - 2.0 * size[1] - 2 * fs.BRIM_MM}
    res["print_fit"] = {"bed_mm": list(bed), "brim_mm": fs.BRIM_MM, "parts": boxes,
                        "note": "bounding boxes with a brim margin; supports and orientation of the full blade parts are not sliced"}
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection

    skipped = []

    def draw(ax, shape, i, j, color):
        try:
            v, tri = cad.tessellate(shape, tol=0.2, angular_tol=0.4)
        except (AttributeError, RuntimeError):                   # a face the kernel does not triangulate: the view is an
            skipped.append(color)                                # illustration, the body is left out of it and counted
            return
        v = np.asarray(v)
        ax.add_collection(PolyCollection(v[np.asarray(tri)][:, :, (i, j)], facecolor=color, edgecolor="none", alpha=0.55))
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), gridspec_kw={"height_ratios": [1.2, 1.2, 0.6]})
    for ax, shapes, i, j, title in ((axes[0], asm, 1, 0, "Açık rotor — üstten"), (axes[1], asm_f, 1, 0, f"Katlı rotor — {clear_to:.1f}° (denetlenen aralığın sonu)"),
                                    (axes[2], asm, 1, 2, "Açık rotor — yandan")):
        for s, col in zip(shapes.solids(), ["#4c78a8", "#f58518", "#888888", "#222222", "#222222"] * 2):
            draw(ax, s, i, j, col)
        ax.set_aspect("equal")
        ax.autoscale_view()
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("yarıçap y [mm]")
        ax.set_ylabel("x [mm]" if j == 0 else "z [mm]")
    basis = "NACA2412 şablon (kontrol dalı)" if c["control"] else "kaynak kanattan türetilmiş (eşdeğer kesit; üretici CAD'i değil)"
    fig.suptitle(f"{spec.name} · D = {dims.diameter_mm:.1f} mm · h = {dims.hinge_radius_mm:.1f} mm · {basis} · tasarım modeli, baskı değil", fontsize=10)
    fig.tight_layout()
    # the plan view of a source-derived rotor shows the vendor's planform to scale: private; the control's is public
    fig.savefig((c["pub"] if c["control"] else c["priv"]) / "rotor.png", dpi=100)
    plt.close(fig)
    res["view"] = {"file": "rotor.png", "body_drawings_left_out": len(skipped),
                   "note": "illustration from the tessellated solids; a body with a face the kernel cannot triangulate is left out of a view"}


def main(argv):
    c = setup(argv)
    res = load(c)
    print(c["spec"].name, "stages", c["stages"], "workers", c["workers"], flush=True)
    joint = hw = None
    for stage in c["stages"]:
        if stage == "screen":
            first = next(iter(res["strength"]))
            res["screening"] = screening(res["strength"][first], first)
        elif stage == "polars":
            stage_polars(c, res)
        elif stage == "aero":
            stage_aero(c, res)
        else:
            if joint is None:
                try:
                    if stage == "solids" or "mass" not in res:
                        joint, hw = stage_solids(c, res)
                    else:
                        joint = clevis.build(c["d"], c["spec"])
                        hw = clevis_kit.hardware_posed(joint)
                except (RuntimeError, ValueError) as exc:
                    # the joint cannot be built as valid solids: that is this candidate's result. Nothing computed on an
                    # earlier, different build is kept beside it.
                    for k in SOLID_KEYS:
                        res.pop(k, None)
                    identify(c, res)
                    res["build_failure"] = {"status": "failed", "reason": str(exc)[:400],
                                            "reading": "the solids of this joint could not be built as valid bodies; no mass, load, fold or "
                                                       "strength number is given for it (the screening rows from sections remain)"}
                    store(c, res)
                    (c["pub"] / "candidate.json").write_text(json.dumps(public(c, res), indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
                    print("BUILD FAILED:", res["build_failure"]["reason"], flush=True)
                    return
            if stage == "reach":
                r = stage_reach(c, res, joint, hw)
                print("reach", round(r["reach_mm"], 1), "play", round(r["play_allowance_mm"], 2), "tilt", round(r["tilt_bound_deg"], 2), "within", r["within_reach"], flush=True)
            elif stage == "fold":
                stage_fold(c, res, joint, hw)
            elif stage == "play":
                res.pop("play_failure", None)
                try:
                    stage_play(c, res)
                except RuntimeError as exc:      # the short joint the played checks use could not be built: recorded, not passed over
                    res.pop("play", None)
                    res["play_failure"] = {"status": "failed", "reason": str(exc)[:300],
                                           "reading": "the shortened joint of the played checks could not be built as valid solids: no played pose was checked"}
                    print("PLAY FAILED:", res["play_failure"]["reason"], flush=True)
            elif stage == "export":
                stage_export(c, res, joint, hw)
        store(c, res)
        (c["pub"] / "candidate.json").write_text(json.dumps(public(c, res), indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
        print("stage done:", stage, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
