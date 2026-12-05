"""The rotor-equivalent load case of one candidate's specimen: external loads as six components, pin hardware, probes.

    ./venv/bin/python reports/prototype_13in_20261118/rotor_loads_20261203/tools/load_case.py B 0.70 p8-t20-c18 fwd55-r73
    ./venv/bin/python .../load_case.py B 0.70 interface --control

Arguments as ``real_profile_20261202/tools/candidate.py``. Reads the candidate's stored load points, rebuilds its
joint for the hinge frame, recomputes each point's free body with ``clevis.loads`` (complete aerodynamic resultant,
zeros for the centrifugal-only control), checks it against the stored record, and writes ``rotor_case.json`` beside the
specimen's ``fe_geometry.json`` (private for a source-derived blade; the control's is public):

- ``load_points``: per point the external wrench about the pin point in the hinge frame (``rotor_fe.external_wrench``:
  centrifugal and aerodynamic parts, no reaction), the hand free body's stop and pin reactions for comparison, and
  what the earlier single-tab loading carried against it;
- ``retention``: head and retainer of the kit's pin hardware with their axial clearance (for a metal pin this is a
  named provisional configuration: no hardware has been chosen);
- ``probes``: fixed regions for the mesh study (the two corners where the stop tail leaves the tab);
- ``fixture``: the earlier single-tab loading, kept as a fixture case.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "real_profile_20261202" / "tools"))
import candidate as cd  # noqa: E402
from pyfoldable.prototype import clevis, clevis_kit, rotor_fe  # noqa: E402

PROBE_RADIUS_MM = 1.0                 # the fixed region a mesh study compares
REFINE_HALF_MM = 1.0                  # half size of the box that gets the local element size: it covers the probe region


def main(argv, check=True, hardware=None):
    """``check=False`` for a geometry variant: its mass differs from the stored candidate's, so the stored free body is not its own.
    ``hardware``: a metal pivot of ``clevis_kit.PIVOT_HARDWARE`` instead of the kit's printed-pin sizes."""
    c = cd.setup(argv)
    d, spec, res = c["d"], c["spec"], cd.load(c)
    fe = (c["pub"] if c["control"] else c["priv"]) / f"fe_{spec.name.lower()}"
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    joint = clevis.build(d, spec)
    fr = joint["meta"]["frame"]
    axes = np.array([fr["e1"], fr["e2"], fr["n"]], dtype=float)
    lever, ref = geo["tab_lever_mm"], geo["reference_case"]
    points = {}
    for name, entry in res["loads"].items():
        ar = entry.get("aero_resultant")
        ld = clevis.loads(joint, entry["rpm"], aero_force_n=ar["force_n"] if ar else [0.0, 0.0, 0.0],
                          aero_moment_nmm=ar["moment_about_point_nmm"] if ar else [0.0, 0.0, 0.0])
        stored = entry.get("with_aero") or entry["centrifugal"]
        agree = {k: [float(stored[k]), float(ld[k])] for k in ("pin_force_inplane_n", "seating_moment_nmm", "pin_axial_force_n", "stop_force_n")}
        if check and any(abs(a - b) > 1e-6 * max(1.0, abs(a)) for a, b in agree.values()):
            raise SystemExit(f"{name}: the recomputed free body is not the stored one: {agree}")
        w = rotor_fe.external_wrench(ld, fr)
        comp = np.array(w["components"])
        scales = {"force_scale_n": float(np.linalg.norm(comp[:3])), "moment_scale_nmm": max(float(np.linalg.norm(comp[3:])), 1.0)}
        tab = rotor_fe.single_tab_wrench(ld["pin_force_inplane_n"], ld["seating_moment_nmm"], abs(ld["pin_couple_about_chord_nmm"]), lever, spec.fold)
        points[name] = {"rpm": entry["rpm"], "aero_included": bool(ar), "wrench": w,
                        "seating_moment_nmm": rotor_fe.seating_moment(comp, spec.fold), "seated": bool(rotor_fe.seating_moment(comp, spec.fold) > 0),
                        "hand_free_body": {"note": "rigid, frictionless pin, the stop reaction at its lever: a hand balance, not applied to the model",
                                           "stop_reaction_on_blade": (axes @ np.asarray(ld["stop_force_vector_n"])).tolist(),
                                           "pin_reaction_on_blade": (axes @ np.asarray(ld["pin_force_n"])).tolist(),
                                           "pin_moment_on_blade_nmm": (axes @ np.asarray(ld["pin_moment_nmm"])).tolist(),
                                           "closure_force_n": ld["equilibrium_residual_force_n"], "closure_moment_nmm": ld["equilibrium_residual_moment_nmm"]},
                        "earlier_single_tab": {"wrench": tab.tolist(), "against_external": rotor_fe.compare(comp, tab, **scales),
                                               "note": "the second model's loading: pin-reaction magnitude as a span pull, the seating moment and the chord "
                                                       "couple as tab forces; it adds shear at the pin, carries no span couple and puts the couple's "
                                                       "tab force where the blade's own force along the pin should be"}}
    ref_point = ref["load_point"]
    if ref_point not in points:
        raise SystemExit(f"the specimen's reference point {ref_point!r} is not a stored load point")
    hw = clevis_kit.pin_hardware(spec)
    T, R, psi, dl = spec.thickness_mm, spec.tab_radius_mm, joint["meta"]["stop_tail_psi_deg"], spec.tail_half_angle_deg
    rho = spec.tail_root_fillet_mm
    corners, sizes, extra = {}, [0.3, 0.15, 0.075], {}
    for sg in (-1, 1):
        if rho > 0.0:                         # the middle of the fillet arc: the region covers the arc, and so does the local size
            f = clevis.tail_root_fillet(R, psi + sg * dl, sg, rho)
            mid = f["on_flank"] + f["on_tab"] - 2.0 * f["centre"]
            corners[sg] = (f["centre"] + rho * mid / np.linalg.norm(mid)).tolist()
            # the region and the box cover the fillet arc; sizes of a quarter, an eighth and a sixteenth of the radius
            sizes, extra = [rho / 4.0, rho / 8.0, rho / 16.0], {"radius_mm": rho, "refine_half_mm": rho, "fillet_radius_mm": rho}
        else:
            corners[sg] = [R * math.cos(math.radians(psi + sg * dl)), R * math.sin(math.radians(psi + sg * dl))]
    across = np.array(corners[1]) - np.array(corners[-1])
    probes = [{"name": f"tail_root_{'low' if sg < 0 else 'high'}", "body": "tongue", "at_mm": corners[sg], "radius_mm": PROBE_RADIUS_MM,
               "refine_half_mm": REFINE_HALF_MM, "thickness_mm": spec.tongue_mm, "path_dir": (-sg * across).tolist(),
               "path_mm": float(np.linalg.norm(across)), "path_band_mm": 0.15, **extra,
               "what": (f"middle of the {rho:g} mm fillet" if rho > 0 else "corner") + f" where the stop tail's flank at {psi + sg * dl:.0f} deg leaves "
                       f"the tab circle (radius {R:.2f} mm); the path crosses the tail root to the other side"} for sg in (-1, 1)]
    # the regions that govern once the tail root is rounded: the three holes with their seats, and the pin that bears on them. One
    # refinement group: both sides of every pin contact get the local size together (the steel side 1.5 times it)
    rh, slot = 0.5 * spec.hole_diameter_mm, 0.5 * spec.tongue_mm + spec.axial_gap_mm
    r_el = 0.5 * (clevis_kit.pivot_retention(hardware)["head"]["diameter_mm"] if hardware else hw.head_diameter_mm)
    ring = {"at_mm": [0.0, 0.0], "refine_shape": "cyl", "hole_radius_mm": rh}
    contact = [{"name": "cheek_hole_neg", "body": "clevis", **ring, "radius_mm": r_el + 0.3, "z_mm": [-0.5 * T - 0.05, -slot + 0.05], "thickness_mm": spec.cheek_mm,
                "what": f"the -z cheek around the pin hole out to {r_el + 0.3:.1f} mm: hole wall, hole edges and the seat of the head"},
               {"name": "cheek_hole_pos", "body": "clevis", **ring, "radius_mm": r_el + 0.3, "z_mm": [slot - 0.05, 0.5 * T + 0.05], "thickness_mm": spec.cheek_mm,
                "what": f"the +z cheek around the pin hole out to {r_el + 0.3:.1f} mm: hole wall, hole edges and the seat of the retainer"},
               {"name": "tongue_hole", "body": "tongue", **ring, "radius_mm": rh + 1.5, "thickness_mm": spec.tongue_mm,
                "what": f"the tongue around the pin hole out to {rh + 1.5:.1f} mm"},
               {"name": "pin_body", "body": "pin", "at_mm": [0.0, 0.0], "refine_shape": "cyl", "radius_mm": 1.0e3, "refine_scale": 1.5,
                "what": "the pin with its head and retainer: the steel side of the hole and seat contacts, meshed at 1.5 times the local size"}]
    doc = {"kind": "pyfoldable.prototype.rotor_case/1", "candidate": spec.name, "control": bool(c["control"]), "joint_sha256": geo["kit_sha256"],
           "specimen_sha256": geo["specimen_sha256"], "fold": int(spec.fold), "frame": rotor_fe.HINGE_FRAME,
           "origin": "pin point P on the pin axis at the tongue mid-plane (the specimen's hinge origin)",
           "reference_point": ref_point, "load_points": points,
           "load_application": {"point": "centre of mass of the outer blade", "at_mm": (axes @ (np.asarray(ld["outer_cg_mm"], dtype=float) - np.asarray(fr["P"], dtype=float))).tolist(),
                                "note": "the wrench is put on the model as a force at this point and the remaining couple. Applied as a dead load it then "
                                        "travels with the blade as the centrifugal load does to first order: a blade that flaps in its clearances is "
                                        "pulled back by its own centrifugal force. Aerodynamic loads follow the blade differently; they are the smaller part"},
           "retained_material": {"tongue_part_volume_mm3": geo["volumes_mm3"]["dil"], "outer_blade_mass_g": ld["outer_mass_g"],
                                 "note": "the specimen keeps the tongue and a short blade stub; the whole outer blade's resultant is applied at the "
                                         "stub's outer end and the model carries no body load, so the stub's own centrifugal load is neither counted "
                                         "twice nor left out. It then crosses the stub section instead of arising along it"},
           "retention": {"configuration": "kit pin hardware: head under the -z cheek, retainer beyond the +z cheek",
                         "status": "the printed pin's own head and clip; for a metal pin a provisional configuration with the same seats (no metal "
                                   "hardware is chosen)",
                         "head": {"diameter_mm": hw.head_diameter_mm, "height_mm": hw.head_height_mm},
                         "clip": {"outer_diameter_mm": hw.clip_seat_mm + 2.0 * hw.clip_arm_mm, "thickness_mm": hw.clip_thickness_mm,
                                  "note": "one ring with the pin in the model; the clip's seat in its groove and its opening are not modelled"},
                         "axial_gap_mm": hw.stack_allowance_mm, "axial_gap_max_mm": hw.stack_allowance_mm + hw.groove_slack_mm, "pin_end_mm": hw.end_mm,
                         "cheek_outer_faces_mm": [-0.5 * T, 0.5 * T], "seat_radius_mm": spec.seat_radius_mm, "seat_land": bool(spec.seat_land)}
           if hardware is None else
           {"configuration": f"metal pivot {hardware}: bearing element under the -z cheek, bearing element beyond the +z cheek",
            "status": clevis_kit.PIVOT_HARDWARE[hardware]["status"], **clevis_kit.pivot_retention(hardware), "parts": clevis_kit.PIVOT_HARDWARE[hardware],
            "cheek_outer_faces_mm": [-0.5 * T, 0.5 * T], "seat_radius_mm": spec.seat_radius_mm, "seat_land": bool(spec.seat_land)},
           "probes": probes + contact, "refine_groups": {**{p["name"].replace("tail_root_", "root"): [p["name"]] for p in probes},
                                                         "contact": [p["name"] for p in contact]},
           "refine_sizes_mm": sizes, "refine_sizes_by_group": {"contact": [0.6, 0.4]}, "tail_root_fillet_mm": rho,
           "fixture": {"wrench": points[ref_point]["earlier_single_tab"]["wrench"],
                       "note": f"one force at the tab hole, lever {lever:.1f} mm: the second model's combined loading of {ref_point}"},
           "frame_private": {"P": [float(v) for v in fr["P"]], "e1": axes[0].tolist(), "e2": axes[1].tolist(), "n": axes[2].tolist()},
           "physical_qualification": False}
    (fe / "rotor_case.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    np.set_printoptions(precision=3, suppress=True)
    for name, p in points.items():
        print(f"{spec.name} | {name} | {p['rpm']:.0f} rpm | external wrench about P (hinge frame): {np.array(p['wrench']['components'])}")
        print("   centrifugal", np.array(p["wrench"]["parts"]["centrifugal"]), "| aerodynamic", np.array(p["wrench"]["parts"]["aerodynamic"]))
        print("   seating", round(p["seating_moment_nmm"], 2), "| hand: stop on blade", np.array(p["hand_free_body"]["stop_reaction_on_blade"]),
              "pin on blade", np.array(p["hand_free_body"]["pin_reaction_on_blade"]), "pin moment", np.array(p["hand_free_body"]["pin_moment_on_blade_nmm"]))
        print("   earlier single tab", np.array(p["earlier_single_tab"]["wrench"]), "| fails on", p["earlier_single_tab"]["against_external"]["failed"])
    print("retention", {k: doc["retention"][k] for k in ("head", "clip", "axial_gap_mm", "axial_gap_max_mm")}, "| probes", [(p["name"], np.round(p["at_mm"], 2)) for p in probes])


if __name__ == "__main__":
    main(sys.argv[1:])
