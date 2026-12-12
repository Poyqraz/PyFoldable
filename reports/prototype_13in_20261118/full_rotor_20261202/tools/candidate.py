"""One full-rotor candidate as solids: mass, loads at its own speed, fold through the whole rotor, play, export.

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/candidate.py B 0.70 interface [--no-export]

Arguments: family, hinge fraction h/R, joint variant (``rotor_family.HARDWARE``); family D also takes the origin.
Needs ``families.json`` (run ``family_study.py`` first): the candidate's speed is the equal-thrust speed found there.
Writes ``candidates/<name>/candidate.json``, STEP files and views. Nothing here is a strength bound, an approved
speed or a physical result; allowables are the exploratory screening values of the earlier records.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

from pyfoldable.prototype import aero, cad, clevis, clevis_kit, mass, rotor_family as rf

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parents[1]
P13 = ROOT / "reports/prototype_13in_20261118"
SCREEN_AT = (8.0, 6000.0)                       # the same condition as family_study.SCREEN_AT

family, fraction, hardware = sys.argv[1], float(sys.argv[2]), sys.argv[3]
origin = next((a for a in sys.argv[4:] if a in rf.ORIGINS), None)
export = "--no-export" not in sys.argv
ct4 = clevis.ClevisSpec(**json.loads((P13 / "CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])
record = json.loads((P13 / "aero/polars_printable_section.json").read_text(encoding="utf-8"))
aero.check_record(ROOT, record)
ref = clevis.reference_design(ROOT)
dims, d, spec = rf.candidate(ROOT, ct4, family, fraction, hardware, origin)
out_dir = HERE / "candidates" / spec.name
out_dir.mkdir(parents=True, exist_ok=True)
study = json.loads((HERE / "families.json").read_text(encoding="utf-8"))
parent = next(p for p in study["parents"] if abs(p["tip_radius_mm"] - dims.tip_radius_mm) < 1e-6)
eq = next(r for r in parent["equal_thrust"] if r["speed_m_s"] == SCREEN_AT[0] and r.get("reference_rpm") == SCREEN_AT[1])
if eq["status"] != "ok":
    raise SystemExit(f"{spec.name}: no equal-thrust speed ({eq.get('reason')}); loads are not computed for it")
rpm, speed = eq["rpm"], SCREEN_AT[0]

b3d = cad._b3d()
joint = clevis.build(d, spec)
fr = joint["meta"]["frame"]
P = np.array(fr["P"])
res = {"kind": "pyfoldable.prototype.rotor_candidate_solids/1", "name": spec.name, "identity": rf.identity(d, spec, dims),
       "joint_sha256": clevis.identity(d, spec), "parent_joint_sha256": clevis.identity(ref, ct4),
       "dimensions": {"family": dims.family, "length_origin": dims.length_origin, "tip_radius_mm": dims.tip_radius_mm,
                      "diameter_mm": dims.diameter_mm, "hinge_radius_mm": dims.hinge_radius_mm, "hub_radius_mm": dims.hub_radius_mm,
                      "fixed_span_mm": dims.fixed_span_mm, "outer_span_mm": dims.outer_span_mm, "scale": dims.scale},
       "spec": spec.__dict__ | {"thickness_mm": spec.thickness_mm}, "hardware": hardware, "physical_qualification": False,
       "material_process": {"material": d.print_model.material, "infill_fraction": d.print_model.infill_fraction,
                            "wall_mm": d.print_model.wall_mm, "note": "mass model of the design; no print of this candidate exists"}}

# ---- mass, centre of gravity, inertia: from the solids
hw = clevis_kit.hardware_posed(joint)
turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
inner, outer, hub = (mass.printed(joint[k], d) for k in ("inner", "outer", "hub"))
pin, clip = mass.printed(hw["pin"], d), mass.printed(hw["clip"], d)
blade2 = [mass.printed(turn(joint[k]), d) for k in ("inner", "outer")] + [mass.printed(turn(hw[k]), d) for k in ("pin", "clip")]
rotor = mass.combine([inner, outer, hub, pin, clip] + blade2)
res["mass"] = {
    "inner_g": inner.mass_g, "outer_g": outer.mass_g, "hub_g": hub.mass_g, "printed_pin_g": pin.mass_g, "clip_g": clip.mass_g,
    "outer_cg_mm": list(outer.cg_mm), "rotor_g": rotor.mass_g, "rotor_cg_mm": list(rotor.cg_mm),
    "rotor_polar_inertia_g_mm2": float(rotor.inertia_about((0.0, 0.0, 0.0))[2, 2]),
    "outer_inertia_about_pin_axis_g_mm2": float(np.array(fr["n"]) @ outer.inertia_about(P) @ np.array(fr["n"])),
    "method": outer.method, "note": "two blades, hub, two printed pins and clips; the inner body's hub connection is the template's"}

# ---- aerodynamic load on the outer blade at the equal-thrust point: per annulus, moments about the pin point
polars = rf.similar_polars(d, ref, record)
row = aero.run_point(d, polars, rpm, speed / (rpm / 60.0 * d.planform.diameter_mm / 1000.0))
if not aero.usable(row):
    raise SystemExit(f"{spec.name}: the equal-thrust point is not covered by the polar data")
nb = d.planform.blade_count
els = [e for e in row["elements"] if e["r_mm"] >= spec.hinge_radius_mm + spec.wall_radius_mm]
t = [e["dT_dr_n_per_m"] * e["width_mm"] / 1000.0 / nb for e in els]
q = [e["dQ_dr_nm_per_m"] / (e["r_mm"] / 1000.0) * e["width_mm"] / 1000.0 / nb for e in els]
T, Dg = math.fsum(t), math.fsum(q)
r_t = math.fsum(e["r_mm"] * x for e, x in zip(els, t)) / T
r_d = math.fsum(e["r_mm"] * x for e, x in zip(els, q)) / Dg
# distributed: thrust along +z and drag along +x at each annulus on the span line through the pin's height
M_dist = sum((np.cross(np.array([0.0, e["r_mm"], P[2]]) - P, np.array([qi, 0.0, ti])) for e, ti, qi in zip(els, t, q)), np.zeros(3))
M_lump = np.cross(np.array([0.0, r_t, P[2]]) - P, np.array([Dg, 0.0, T]))
res["aero"] = {"rpm": rpm, "forward_speed_m_s": speed, "J": row["J"], "rotor_thrust_n": row["thrust_n"], "rotor_torque_nm": row["torque_nm"],
               "rotor_power_w": row["power_w"], "tip_speed_m_s": rpm * 2 * math.pi / 60.0 * dims.tip_radius_mm / 1000.0,
               "reynolds_query": row["reynolds_query"], "mach_query": row["mach_query"],
               "outer_thrust_n": T, "outer_drag_n": Dg, "thrust_radius_mm": r_t, "drag_radius_mm": r_d,
               "annuli_on_outer": len(els), "moment_about_pin_distributed_nmm": M_dist.tolist(),
               "moment_about_pin_lumped_nmm": M_lump.tolist(),
               "note": "annuli from the wall radius outward; chordwise position of the aerodynamic centre and the pitching moment "
                       "are not included (span-line loads): torsion about the span is not assessed"}

# ---- loads and hand strength rows: centrifugal alone, and with the aerodynamic resultants
cases = {"centrifugal": clevis.loads(joint, rpm), "with_aero": clevis.loads(joint, rpm, T, Dg, r_t)}
res["loads"] = cases
res["strength"] = {k: clevis.strength(joint, v) for k, v in cases.items()}
cf_rows = [r for r in res["strength"]["centrifugal"] if r["rpm_screening"]]
low = min(cf_rows, key=lambda r: r["rpm_screening"])
res["screening"] = {"governing_row": low["key"], "rpm_screening_centrifugal": low["rpm_screening"], "equal_thrust_rpm": rpm,
                    "ratio_to_equal_thrust_rpm": low["rpm_screening"] / rpm,
                    "basis": "hand rows with the exploratory allowables and the design's safety factor; no contact solution exists for this "
                             "candidate, and the CT4 contact results are not transferred to it"}
# seating: the moment about the pin axis against pin friction (exploratory coefficient)
for k, c in cases.items():
    c["friction_moment_nmm"] = rf.PIN_FRICTION * c["pin_force_inplane_n"] * spec.pin_diameter_mm / 2.0
    c["seating_over_friction"] = c["seating_moment_nmm"] / c["friction_moment_nmm"] if c["friction_moment_nmm"] else None
print(f"{spec.name}: outer {outer.mass_g:.2f} g, CF {cases['centrifugal']['cf_force_n']:.1f} N at {rpm:.0f} rpm, "
      f"seating {cases['with_aero']['seating_moment_nmm']:.1f} N·mm, governing {low['key']} {low['rpm_screening']:.0f} rpm", flush=True)

# ---- fold through the whole rotor: own inner blade at 1 deg (refined), the hub, the other blade and the hardware at 5 deg
sw = clevis.sweep(joint, step_deg=1.0)
res["sweep"] = {k: v for k, v in sw.items() if k != "rows"}
rest_bodies = clevis.others(joint) + (("opposite outer blade (open)", turn(joint["outer"])), ("pin", hw["pin"]), ("clip", hw["clip"]))
rest = clevis.sweep(joint, step_deg=5.0, limit_deg=sw["clear_to_deg"], others=rest_bodies)
fold_rows = [r for r in rest["rows"] if spec.fold * r[0] > 0 and abs(r[0]) <= sw["clear_to_deg"] + 1e-9]
res["rotor_sweep"] = {"names": rest["names"], "rows": rest["rows"], "failed_poses_deg": rest["failed_poses_deg"],
                      "clear": bool(fold_rows and not any(clevis.blocked(r[2:]) for r in fold_rows)
                                    and not clevis.blocked(next(r for r in rest["rows"] if r[0] == 0.0)[2:]))}
# both blades folded together: the other outer blade at the same fold angle (the opposite hand of rotation about z)
both = []
v_outer = clevis.volume(joint["outer"])
for a in (30.0, 60.0, sw["clear_to_deg"]):
    mine = clevis.outer_at(joint, spec.fold * a)
    both.append([a, clevis.contact(mine, turn(mine), v_outer)])
res["both_folded"] = {"rows": both, "clear": not any(clevis.blocked([v]) for _, v in both)}
# play: the admissible extreme poses along the path, whole outer body against the inner body and the hardware
poses = clevis.admissible_play(joint)
angles = [0.0, 20.0, 45.0, 70.0, max(sw["clear_to_deg"] - 2.0, 0.0)]
path = clevis.path_check(joint, poses, angles, extra=(("pin", hw["pin"]), ("clip", hw["clip"])))
res["play"] = clevis.play(spec)
res["path_check"] = {"angles_deg": angles, "poses": len(poses), "blocked": {k: v["blocked_at_deg"] for k, v in path["poses"].items() if v["blocked_at_deg"]},
                     "note": "the printed pin is modelled at its middle diameter; a pose that binds on it is a fit question, reported, not hidden"}
rock = res["play"]["rocking_deg"]
res["play_limit"] = clevis.play_limit(joint, sw["clear_to_deg"], {"nominal": ((0.0, 0.0), 0.0), "rock +u": ((rock, 0.0), 0.0),
                                                                  "rock -u": ((-rock, 0.0), 0.0)})
res["folded_envelope"] = clevis.folded_envelope(d, spec, sw["clear_to_deg"])
res["surface"] = clevis.surface_report(d, spec)

# ---- printability of the parts as bodies: bounding boxes against the P1S bed (256 mm), flat and across the diagonal
bed = d.print_model.bed_mm
parts = {"inner": joint["inner"], "outer": joint["outer"], "hub": joint["hub"]}
boxes = {}
for k, s in parts.items():
    bb = s.bounding_box()
    size = sorted((bb.size.X, bb.size.Y, bb.size.Z), reverse=True)
    boxes[k] = {"size_mm": [bb.size.X, bb.size.Y, bb.size.Z], "longest_mm": size[0],
                "fits_axis": size[0] <= bed[0], "fits_diagonal": size[0] <= math.hypot(bed[0], bed[1]) - 2.0 * size[1]}
res["print_fit"] = {"bed_mm": list(bed), "parts": boxes,
                    "note": "bounding boxes only: orientation, supports and toolpaths of this candidate are not sliced here"}

if export:
    (out_dir / "step").mkdir(exist_ok=True)
    files = {}
    asm = b3d.Compound([joint["inner"], joint["outer"], joint["hub"], hw["pin"], hw["clip"], turn(joint["inner"]), turn(joint["outer"]),
                        turn(hw["pin"]), turn(hw["clip"])])
    folded = clevis.outer_at(joint, spec.fold * sw["clear_to_deg"])
    asm_f = b3d.Compound([joint["inner"], folded, joint["hub"], hw["pin"], hw["clip"], turn(joint["inner"]), turn(folded), turn(hw["pin"]),
                          turn(hw["clip"])])
    for name, shape in {"ic_kanat": joint["inner"], "dis_kanat": joint["outer"], "gobek": joint["hub"], "pim": hw["pin"], "klips": hw["clip"],
                        "rotor_acik": asm, "rotor_katli": asm_f}.items():
        path_ = out_dir / "step" / f"{name}.step"
        b3d.export_step(shape, str(path_))
        files[f"step/{name}.step"] = {"sha256": hashlib.sha256(path_.read_bytes()).hexdigest(), "bytes": path_.stat().st_size}
    res["files"] = files

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from pyfoldable.application import figure_style

    def draw(ax, shape, i, j, color):
        v, tri = cad.tessellate(shape, tol=0.2, angular_tol=0.4)
        v = np.asarray(v)
        ax.add_collection(PolyCollection(v[np.asarray(tri)][:, :, (i, j)], facecolor=color, edgecolor="none", alpha=0.55))

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), gridspec_kw={"height_ratios": [1.2, 1.2, 0.6]})
    for ax, shapes, i, j, title in (
            (axes[0], asm, 1, 0, "Açık rotor — üstten (pim ekseni boyunca bakış)"),
            (axes[1], asm_f, 1, 0, f"Katlı rotor — {sw['clear_to_deg']:.1f}° (katı model serbest aralığının sonu)"),
            (axes[2], asm, 1, 2, "Açık rotor — yandan")):
        for s, c in zip(shapes.solids() if hasattr(shapes, "solids") else [shapes], ["#4c78a8", "#f58518", "#888888", "#222222", "#222222"] * 2):
            draw(ax, s, i, j, c)
        ax.set_aspect("equal")
        ax.autoscale_view()
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("yarıçap y [mm]")
        ax.set_ylabel("x [mm]" if j == 0 else "z [mm]")
    fig.suptitle(f"{spec.name} · D = {dims.diameter_mm:.1f} mm · mafsal h = {dims.hinge_radius_mm:.1f} mm · tasarım modeli, baskı değil", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_dir / "rotor.png", dpi=110)
    plt.close(fig)

(out_dir / "candidate.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
print(f"fold clear to {sw['clear_to_deg']:.2f} deg (law {sw['law_travel_deg']:.1f}), stop engages {sw['stop_engages']}, rotor clear "
      f"{res['rotor_sweep']['clear']}, both folded clear {res['both_folded']['clear']}, play-blocked poses {len(res['path_check']['blocked'])}")
