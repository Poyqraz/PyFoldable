"""The public summary of the SolidWorks rotor record: what ``sw_rotor.py`` reported, without paths or blade geometry.

    python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/sw_summary.py B3

Reads ``outputs/private/fold_dynamics_20261205/solidworks_<KEY>/sw_report.json`` (the copy of the report written beside
the native files) and writes ``assembly/solidworks_<KEY>.json``: application and licence, parts with masses, the
relationships, configurations, the fold end SolidWorks finds, interference per configuration, rotor mass properties,
Motion Analysis facts, set-up and what its runs gave, the replays, the reopen check and file names with size
and SHA-256. Left out: bounds, centres of mass and placements of the blade parts (source-derived geometry), and the
rotor's open and packed extents (``ENVELOPE_PRIVATE`` says why).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[2] / "outputs/private/fold_dynamics_20261205"
IMPORTED = ("gobek_alt", "gobek_ust", "ic_kanat_kok", "dis_kanat")
# the packed length is twice hinge radius plus wall radius, and the wall radius is a published fraction of the source blade's chord
ENVELOPE_PRIVATE = "private: the extents of the open and packed rotor give the source blade's chord at the joint back (sw_report.json, private package)"


def main(key: str):
    r = json.loads((PRIVATE / f"solidworks_{key}" / "sw_report.json").read_text(encoding="utf-8"))
    checks = {}
    for cfg, c in r["checks"].items():
        if not isinstance(c, dict) or "interference" not in c:
            continue
        rot = c["rotor_solidworks"]
        checks[cfg] = {"interference": {k: c["interference"][k] for k in ("count", "total_volume_mm3", "pose", "detected")},
                       "rotor_mass_g": rot["mass_g"], "rotor_centre_of_mass_mm": rot["centre_of_mass_mm"],
                       "rotor_inertia_about_shaft_axis_kg_m2": rot["inertia_about_shaft_axis_kg_m2"],
                       "rotor_mass_summed_from_parts_g": c["rotor_summed_from_parts"]["mass_g"],
                       "blade_mass_g": [c[f"blade_{i}_solidworks_selection"]["mass_g"] for i in (1, 2)],
                       "envelope_mm": {"size": ENVELOPE_PRIVATE, **{k: c["bounding_box_mm"][k] for k in ("method",) if k in c["bounding_box_mm"]}}}
    ob, ma = r["outer_blade_inertia_about_pin_axis"], r.get("motion_analysis") or {}
    extra = PRIVATE / f"solidworks_{key}" / "sw_extra_views.json"               # written by sw_extra_views.py when it was run
    probe = (json.loads(extra.read_text(encoding="utf-8")).get("joint") or {}).get(key) if extra.exists() else None
    shifted = PRIVATE / f"solidworks_{key}" / "sw_float_check.json"             # written by sw_float_check.py when it was run
    fl = json.loads(shifted.read_text(encoding="utf-8")) if shifted.exists() else None
    out = {"schema": "pyfoldable.prototype.solidworks_rotor/1", "physical_qualification": False, "key": key,
           "application": "SOLIDWORKS", "revision": r["solidworks"]["revision"], "license": r["solidworks"]["license_type_meaning"],
           "route": "COM automation from Windows Python (pywin32); tools/sw_rotor.py",
           "native_documents": f"private: <home>/Documents/PyFoldable_CAD/{PRIVATE.name}/<KEY>/ with a copy under outputs/private/{PRIVATE.name}/solidworks_<KEY>/",
           "imported_geometry": "gobek_alt, gobek_ust, ic_kanat_kok and dis_kanat are STEP imports saved as native part files: imported bodies with no feature history, "
                                "labelled so in each part. The pivot and clamp hardware are native features (simplified cylinders and hexagons, no threads). The parametric "
                                "source is the repository generator",
           "components": {k: {x: v[x] for x in ("component", "part", "role") if x in v} for k, v in r["components"].items()},
           "relationships": r["relationships"], "hardware": r["hardware"],
           "parts": {k: ({x: v.get(x) for x in ("solid_bodies", "mass_g", "volume_mm3", "density_kg_m3") if v.get(x) is not None} if k not in IMPORTED else
                         {**{x: v.get(x) for x in ("solid_bodies", "mass_g") if v.get(x) is not None},
                          **({"volume_against_generator_percent": v["compare_with_json"].get("volume_difference_percent")} if isinstance(v.get("compare_with_json"), dict) else {})})
                     for k, v in r["parts"].items()},
           "configurations": {k: {x: v[x] for x in ("components_suppressed", "mates_suppressed", "fold_angles_deg", "largest_rotation_error_deg", "largest_translation_error_mm") if x in v}
                              for k, v in r["configurations"].items()},
           "fold_check": r["fold_check"],
           "fold_end": {"deg": r["fold_end"]["deg"], "used": r["fold_end"]["used"],
                        "interference_of_the_outer_blades_by_angle": [{"deg": x["deg"], "outer_blade_interference_mm3": x["outer_blade_interference_mm3"], "pairs": len(x["pairs"])}
                                                                       for x in r["fold_end"]["interference_of_the_outer_blades_by_angle"]]},
           "checks": checks, "withheld": {"keys": ["checks.*.envelope_mm.size"], "reason": ENVELOPE_PRIVATE}, "interference_settings": r["interference_settings"],
           "interference_by_configuration": {k: {x: v[x] for x in ("count", "total_volume_mm3", "pose") if x in v} for k, v in (r.get("interference_by_configuration") or {}).items()},
           "fold_end_probe": None if not probe else {
               "what": "the outer blade turned past the folded angle in memory (nothing saved): what interferes first. Touching without overlap is not "
                       "interference in these settings, so zero at the folded angle alone does not show that a stop engages; this probe does",
               "folded_angle_deg": probe["folded_angle_deg"], "pieces": len(probe["first_contact_probe"]),
               "past_the_end_by_deg": [p["folded_past_the_end_by_deg"] for p in probe["first_contact_probe"]],
               "volume_mm3": [p["volume_mm3"] for p in probe["first_contact_probe"]],
               "where": "owner-private record (its distance from the pin axis is a length of the joint)"},
           "float_check": None if not fl else {
               "what": "one outer blade shifted in the plane normal to its pin axis, in memory (nothing saved), and its interference with its own inner blade read. "
                       "The sleeve stays where it is in this check, so the blade overlaps the sleeve by the shift itself: that pair is not the question and is not counted",
               "float_mm": fl["float_mm"], "fold_deg": sorted({c["fold_deg"] for c in fl["cases"]}), "shifts": sorted({c["shift"] for c in fl["cases"]}),
               "cases_up_to_the_folded_angle": sum(1 for c in fl["cases"] if c["fold_deg"] <= r["fold_end"]["deg"]),
               "of_them_with_the_outer_blade_in_its_inner_blade": sum(1 for c in fl["cases"] if c["fold_deg"] <= r["fold_end"]["deg"] and c["outer_blade_1_against_its_inner_blade"]),
               "control_past_the_folded_angle": [{"fold_deg": c["fold_deg"], "shift": c["shift"], "in_its_inner_blade": c["outer_blade_1_against_its_inner_blade"],
                                                  "volume_mm3": c["volume_mm3"]} for c in fl["cases"] if c["fold_deg"] > r["fold_end"]["deg"]]},
           "outer_blade_about_its_pin_axis": {"inertia_g_mm2": ob["g_mm2"], "mass_g": ob["mass_g"], "design_model_inertia_g_mm2": r["design_mass_model_for_comparison"]["outer_inertia_about_pin_axis_g_mm2"],
                                              "how": ob.get("how")},
           "inertia_method": r["inertia_method"],
           "exploded_view": {k: r["exploded_view"][k] for k in ("configuration", "steps_in_order", "components_that_must_not_move", "largest_difference_over_all_components_mm", "saved_state")
                             if k in r["exploded_view"]},
           "kinematic_sequence": {k: v for k, v in r["kinematic_sequence"].items() if k != "frame_folder"},
           "motion_analysis": {"status": "not run for this build (see failed_or_skipped)"} if "facts" not in ma else
                              {"facts": ma["facts"], "setup": ma["setup"], "gravity_check": ma.get("gravity_check"), "output_sampling": ma.get("output_sampling"),
                               "runs": ma["runs"], "tried_and_not_used": ma.get("tried_and_not_used"),
                               "statement": "a SolidWorks Motion solution with its own declared contact and friction values and a frictionless pin: a cross-check of the sequence, "
                                            "not a calibration of the fold-cycle model and not a measurement"},
           "playback": {k: {x: v[x] for x in ("csv", "csv_sha256", "rows", "every_nth_row_used", "frames", "caption_on_every_frame", "shaft_scale", "largest_pose_error_deg", "gif", "mp4")
                            if x in v} for k, v in (r.get("playback") or {}).items()},
           "reopen_check": r["reopen_check"], "failed_or_skipped": r["failed_or_skipped"], "superseded_failures": r.get("superseded_failures"),
           "documents_open_before_not_ours": len(r["documents_open_before_not_ours"]), "foreign_documents_untouched": r["foreign_documents_untouched"],
           "files": {"count": len(r["files"]), "native_and_exports": [f for f in r["files"] if "/" not in f["file"] and "\\" not in f["file"]],
                     "folders": "captures, frame sets and motion tables are listed with their hashes in the private report"},
           "limits": ["a CAD model and its own mass properties: nothing printed, weighed or assembled", "the STEP exports were written with the pose checked and were not re-imported here",
                      "fastener heads, sockets and threads are not modelled; the hub has no counterbores or nut pockets"]}
    (HERE / "assembly").mkdir(exist_ok=True)
    text = json.dumps(out, indent=1, ensure_ascii=False, default=float)
    for leak in ("Users", "\\\\wsl", "cancor", "poyqraz"):
        if leak in text:
            raise SystemExit(f"a local path or name would be published ({leak})")
    (HERE / "assembly" / f"solidworks_{key}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(key, "components", len(out["components"]), "configurations", list(out["configurations"]), "files", out["files"]["count"])


if __name__ == "__main__":
    main(sys.argv[1])
