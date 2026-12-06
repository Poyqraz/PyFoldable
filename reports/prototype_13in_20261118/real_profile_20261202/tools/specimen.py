"""A candidate's short joint specimen: its own identity, solids, print frames and contact-model geometry.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/specimen.py B 0.70 ct4 [--control]

Needs the candidate's record (``candidate.py`` through its ``solids`` stage: the specimen's reference loads are the
candidate's own, never another specimen's). Writes, privately for a source-derived blade and under ``candidates/``
for the template control: STEP in the hinge frame (``fe_<name>/``: the contact model reads these), STL in the print
pose, ``fe_geometry.json`` and ``specimen.json``.

This is a design draft with its own identity. It is **not** an issued kit: it has no protocol, no load steps, no
fixture drawing and no operator instructions, and nothing of the CT4 kit's is inherited by it, pin compatibility
included. Physical qualification is false.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate as cd  # noqa: E402
import common as cm  # noqa: E402
from pyfoldable.prototype import cad, clevis, clevis_kit  # noqa: E402

STUBS = ((12.0, 15.0), (12.0, 14.0), (12.0, 16.0), (14.0, 15.0))    # tried in this order: the kernel refuses some lengths on some blades
# A later record may ask for another specimen layout (``clevis.specimen`` options, e.g. tongue_flat="far_side"): it sets both of
# these, and the layout's name is part of the specimen's identity. The defaults are the layout of every specimen made so far.
OPTIONS = {}
LAYOUT = "both parts on the edge flat"


def main(argv):
    c = cd.setup(argv)
    d, spec = c["d"], c["spec"]
    res = cd.load(c)
    if "loads" not in res:
        raise SystemExit("run candidate.py (solids stage) first: the specimen takes the candidate's own loads")
    b3d = cad._b3d()
    sp = stub = None
    # a candidate that has a specimen keeps its stub lengths: they are part of the identity its contact solutions answer to,
    # and a length the kernel refused when the specimen was made can build later (the forward 12/15 stub, since 2026-12-03)
    kept = tuple((res.get("specimen") or {}).get("stub_mm") or ())
    for stub in ((kept,) if kept else ()) + tuple(s for s in STUBS if s != kept):
        try:
            sp = clevis.specimen(d, spec, stub_mm=stub, **OPTIONS)
            break
        except RuntimeError as exc:
            print("stub", stub, "refused by the kernel:", str(exc)[:120], flush=True)
    if sp is None:
        raise SystemExit("no stub length gave valid specimen solids")
    root = (c["pub"] if c["control"] else c["priv"])
    fe = root / f"fe_{spec.name.lower()}"
    out = root / "specimen"
    fe.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    back = sp["meta"]["location"].inverse()
    inner, outer = clevis.print_oriented(sp)
    files = {}
    for part, key, printed in (("catal", "inner", inner), ("dil", "outer", outer)):
        for path, shape, kind in ((fe / f"{spec.name}_{part}_hinge.step", back * sp[key], "step"), (out / f"{spec.name}_{part}.stl", printed, "stl")):
            if kind == "step":
                b3d.export_step(shape, str(path))
            else:
                b3d.export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
            files[f"{path.parent.name}/{path.name}"] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    if sp.get("edge_gauge") is not None:                           # the clevis edge its print flat cut off, as a body of its own (hinge frame)
        for path, shape, kind in ((fe / f"{spec.name}_kenar_mastari_hinge.step", back * sp["edge_gauge"], "step"), (out / f"{spec.name}_kenar_mastari.stl", back * sp["edge_gauge"], "stl")):
            if kind == "step":
                b3d.export_step(shape, str(path))
            else:
                b3d.export_stl(shape, str(path), tolerance=0.01, angular_tolerance=0.1)
            files[f"{path.parent.name}/{path.name}"] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    m, s = sp["meta"], spec
    name, entry = next(iter(res["loads"].items()))
    ld = entry.get("with_aero") or entry["centrifugal"]
    joint_sha = clevis.identity(d, spec)
    key = {"kind": "pyfoldable.prototype.candidate_specimen/1", "joint": joint_sha, "stub_mm": list(stub),
           "fixtures": [clevis.CLAMP_MM, clevis.TAB_MM, clevis.TAB_HOLE_MM], "layout": LAYOUT,
           "pins": clevis_kit.printed_pins(spec), "metal_pin_mm": spec.pin_diameter_mm}
    identity = hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()
    reference = {"load_point": name, "rpm": entry["rpm"], "pin_force_n": ld["pin_force_inplane_n"], "seating_moment_nmm": ld["seating_moment_nmm"],
                 # the flap couple (about the chord axis) is what the load tab can apply; the couple about the span axis is recorded
                 # and not applied: a single tab force on the span line has no moment about it
                 "pin_couple_nmm": abs(ld.get("pin_couple_about_chord_nmm", ld["pin_couple_nmm"])), "pin_axial_force_n": ld["pin_axial_force_n"],
                 "pin_couple_about_span_nmm_not_applied": ld.get("pin_couple_about_span_nmm"), "outer_mass_g": ld["outer_mass_g"],
                 "aero_included": ld["aero_included"]}
    geo = {"kit_sha256": joint_sha, "specimen_sha256": identity, "candidate": spec.name, "skin": s.skin,
           "frame": "hinge frame: x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis)", "units": "mm",
           "hole_diameter_mm": s.hole_diameter_mm, "pin_diameter_mm": s.pin_diameter_mm, "tongue_mm": s.tongue_mm, "cheek_mm": s.cheek_mm,
           "axial_gap_mm": s.axial_gap_mm, "thickness_mm": s.thickness_mm, "lap_radius_mm": s.lap_radius_mm, "wall_radius_mm": s.wall_radius_mm,
           "root_length_mm": s.root_length_mm, "tab_radius_mm": s.tab_radius_mm, "tail_reach_mm": s.tail_reach_mm,
           "tail_half_angle_deg": s.tail_half_angle_deg, "radial_gap_mm": s.radial_gap_mm, "tab_lever_mm": m["tab_lever_mm"],
           "fold": int(s.fold),      # +1: the blade folds toward the leading edge (-u); the seating force on the tab is fold x (+u)
           "clamp_hole_to_pin_mm": m["clamp_hole_to_pin_mm"], "clamp_from_v_mm": -(s.wall_radius_mm + s.root_length_mm + stub[0]),
           "tab_hole_mm": clevis.TAB_HOLE_MM, "stop_lever_mm": m["stop_lever_mm"], "cheek_band_uv_mm": m.get("cheek_band_uv_mm"),
           "printed_pin_diameters_mm": list(clevis_kit.printed_pins(spec)), "volumes_mm3": {"catal": sp["inner"].volume, "dil": sp["outer"].volume},
           "reference_case": reference, "print": clevis.print_layer_axes(spec, **OPTIONS),
           "print_note": "bed normal of each body in the hinge frame; the layers stack along it (clevis.print_layer_axes: the rotation "
                         "clevis.print_oriented applies)"}
    (fe / "fe_geometry.json").write_text(json.dumps(geo, indent=1, default=float), encoding="utf-8")
    sw = clevis.sweep_to_contact(sp, step_deg=3.0)
    size = lambda x: [x.bounding_box().size.X, x.bounding_box().size.Y, x.bounding_box().size.Z]     # noqa: E731
    doc = {"kind": "pyfoldable.prototype.candidate_specimen/1", "status": "design draft with its own identity: not an issued kit (no protocol, "
           "no load steps, no fixture drawing, no operator instructions); not sliced by the operator, not printed",
           "name": spec.name, "specimen_sha256": identity, "joint_sha256": joint_sha, "candidate_sha256": res["identity"]["candidate_sha256"],
           "basis": res["identity"]["basis"], "stub_mm": list(stub), "print": clevis.print_layer_axes(spec, **OPTIONS), "print_base": m["print_base"],
           "print_pose_size_mm": {"catal": size(inner), "dil": size(outer)}, "volume_mm3": {"catal": clevis.volume(inner), "dil": clevis.volume(outer)},
           "tab_lever_mm": m["tab_lever_mm"], "clamp_hole_to_pin_mm": m["clamp_hole_to_pin_mm"], "stop_lever_mm": m["stop_lever_mm"],
           "reference_loads": reference,
           "sweep": {k: v for k, v in sw.items() if k != "rows"},
           "pins": {"printed_mm": list(clevis_kit.printed_pins(spec)), "metal_mm": spec.pin_diameter_mm,
                    "note": "a pin of the same diameter as another kit's fits the hole; that does not make this specimen that kit, and no "
                            "load step, allowable or contact result of another kit applies to it"},
           "inherited_from_ct4": "nothing: geometry, loads, contact model and any future protocol are this specimen's own",
           "files": files, "physical_qualification": False}
    (out / "specimen.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    res["specimen"] = {k: doc[k] for k in ("specimen_sha256", "stub_mm", "print_pose_size_mm", "tab_lever_mm", "stop_lever_mm", "reference_loads", "sweep")}
    cd.store(c, res)
    (c["pub"] / "candidate.json").write_text(json.dumps(cd.public(c, res), indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    print(spec.name, "specimen", identity[:12], "stub", stub, doc["print_pose_size_mm"], "fold clear to", sw["clear_to_deg"], "stop engages", sw["stop_engages"],
          "| reference", {k: round(v, 2) if isinstance(v, float) else v for k, v in reference.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
