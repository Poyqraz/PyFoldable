"""Path-free public summary of the private SolidWorks record of R13B (``outputs/private/r13_closure_20261210/R13B/solidworks/SW_R13B.json``
with ``occ_volumes.json`` and ``occ_access.json`` beside it, written by the private scripts ``outputs/review/r13c/sw/sw_r13b.py`` and
``occ_checks.py``): counts, verdicts, angles, masses and volume ratios only; no coordinates, contact places, part extents, chord-scaled
lengths, clear radii in the joint or machine paths. Adapted from ``full_rotor_13in_20261209/tools/sw_public.py`` (archived, unchanged).

    ./venv/bin/python reports/prototype_13in_20261118/r13_closure_20261210/tools/sw_public.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PRIV = HERE.parents[2] / "outputs/private/r13_closure_20261210/R13B/solidworks"


def kind(key):
    return key.rsplit("_", 1)[0] if key[-1].isdigit() else key


def pair_kinds(rows):
    return sorted({" / ".join(sorted(kind(k) for k in r["pair"])) for r in rows})


def interference(cfg):
    out = {}
    for mode in ("overlaps", "touching_counted"):
        rows = cfg[mode]
        out[mode] = {"pairs": len(rows), "expected": sum(r["expected"] for r in rows), "unexpected": sum(not r["expected"] for r in rows),
                     "pair_kinds": pair_kinds(rows), "largest_overlap_mm3": round(max([r["volume_mm3"] for r in rows] or [0.0]), 6),
                     "unexpected_pairs": [{"pair": sorted(kind(k) for k in r["pair"]), "volume_mm3": round(r["volume_mm3"], 6)}
                                          for r in rows if not r["expected"]]}
    return out


def status(s):
    return {"mates_total": s["mates_total"], "mates_active": s["mates_active"], "mates_suppressed": s["mates_suppressed"],
            "mates_with_error": len(s["mates_with_error"]), "mates_with_warning": len(s["mates_with_warning"]),
            "whats_wrong_count": s["whats_wrong_count"], "over_defined_components": len(s["over_defined_components"]),
            "components_by_constraint_status": {k: len(v) for k, v in s["components_by_constraint_status"].items()}}


BOUND = 1e-5                                                      # the native -> STEP -> re-import volume bound set before R13's run
HUB_SEATING = {"head_on_washer": "distance", "washer_on_counterbore_floor": "distance", "nut_against_trap_ceiling": "distance",
               "nut_flats_in_the_trap": "flats", "screw_end_beyond_the_nut_face_mm": "value"}
PIVOT_SEATING = {"head_side_washer_on_its_seat": "distance", "screw_head_on_its_washer": "distance", "nut_side_washer_on_its_seat": "distance",
                 "nut_on_its_washer": "distance", "sleeve_through_both_cheeks": "through", "screw_end_beyond_the_nut_face": "separation"}


def reimport_bound(d):
    """The re-import bound as the record states it: a number, or the one number in the record's tolerance sentence; else refuse."""
    r = d["step_reimport"]
    if isinstance(r.get("bound"), (int, float)):
        return float(r["bound"])
    found = re.findall(r"within ([0-9.]+e-?[0-9]+)", r["tolerance"])
    if len(found) != 1:
        raise SystemExit(f"no single bound in the record's tolerance: {r['tolerance']!r}")
    return float(found[0])


def hardware_volumes(d):
    """The hardware parts' re-import volume deviations, counted from the record (SolidWorks accuracy 2, re-import over native)."""
    rows = [c for c in d["step_reimport"]["components"] if c["part"] and c["part"].startswith(("m3_", "pivot_"))]
    if not rows:
        raise SystemExit("no hardware components in step_reimport")
    return {"components": len(rows), "largest_deviation_max_vs_native_max": max(abs(c["ratio_max_to_native_max"] - 1) for c in rows),
            "largest_deviation_default_vs_native_default": max(abs(c["ratio_default_to_native_default"] - 1) for c in rows)}


def seating(sd):
    """Distances and verdicts only, key by key from a whitelist; an unknown key in the record stops the summary (no place or coordinate can
    pass through)."""
    def row(r, allowed):
        unknown = set(r) - set(allowed)
        if unknown:
            raise SystemExit(f"seating: unpublished keys {sorted(unknown)}")
        out = {}
        for k, how in allowed.items():
            v = r[k]
            if how == "distance":
                out[k + "_mm"] = round(float(v["distance_mm"]), 4)
            elif how == "value":
                out[k] = round(float(v), 4)
            elif how == "flats":
                out["nut_flats_largest_angle_to_the_trap_walls_deg"] = round(float(v["largest_angle_deg"]), 4)
                out["nut_flat_to_trap_wall_mm"] = [round(float(x), 4) for x in v["flat_to_wall_mm"]]
            elif how == "through":
                out["sleeve_through_both_cheeks"] = bool(v["through_both"])
            elif how == "separation":                                      # parallel faces that do not face each other: their plane offset
                out[k + "_mm"], out[k + "_nominal_mm"] = round(float(v["plane_separation_mm"]), 4), round(float(v["nominal_mm"]), 4)
        return out
    return {"hub_screws": {i: row(r, HUB_SEATING) for i, r in sd["hub_screws"].items()},
            "pivot_stacks": {k: row(r, PIVOT_SEATING) for k, r in sd["pivot_stacks"].items()},      # every check required
            "nut_side_washer_note": "the S3C sleeve is 0.15 mm longer than the knuckle: the nut-side washer is clamped on the sleeve's end, "
                                    "0.15 mm off its seat (nominal play)",
            "threads": sd["threads"]}


def main():
    d = json.loads((PRIV / "SW_R13B.json").read_text(encoding="utf-8"))
    vol = json.loads((PRIV / "occ_volumes.json").read_text(encoding="utf-8")) if (PRIV / "occ_volumes.json").exists() else None
    acc = json.loads((PRIV / "occ_access.json").read_text(encoding="utf-8")) if (PRIV / "occ_access.json").exists() else None
    m, cf, i = d["mates"], d["configurations"], d["interference"]
    types = {}
    for row in m["created"]:
        types[row["type"]] = types.get(row["type"], 0) + 1
    comps = {}
    for key in d["component_names"]:
        comps[kind(key)] = comps.get(kind(key), 0) + 1
    fold = {f"blade_{k}": {"fold_angle_deg": round(v["fold_angle_deg"], 6), "axis_dot_pin_axis": round(v["axis_dot_n"], 9),
                           "pad_on_facet": isinstance(v["pad_facet_closest_distance_mm"], float) and v["pad_facet_closest_distance_mm"] < 1e-6}
            for k, v in d["fold"]["blades"].items()}
    ms = d["mass"]
    out = {
        "schema": "pyfoldable.prototype.solidworks_assembly_public/2", "physical_qualification": False, "key": d["key"], "design": d["design"],
        "release": d["release"], "previous_release": d.get("previous_release"),
        "record": "r13_closure_20261210", "supersedes": "full_rotor_13in_20261209/solidworks_R13.json for the assembly (the archived record is unchanged)",
        "solidworks": f'{d["solidworks"]["version"]} (revision {d["solidworks"]["revision"]})',
        "assembly": {"components": len(d["component_names"]), "components_by_kind": comps, "blade_2": d["frames"]["blade_2"],
                     "materials": {"printed_g_cm3": d["materials"]["printed"]["density_kg_m3"] / 1000, "hardware_g_cm3": d["materials"]["hardware"]["density_kg_m3"] / 1000,
                                   "how": d["materials"]["how"]},
                     "fixed": "gobek_alt (lower hub half) only; every other component placed by mates",
                     "mates": {"count": m["count"], "by_type": types,
                               "scheme": "hub halves: concentric (rotation locked) + split-gap distance; screws, washers, nuts: concentric (rotation locked) "
                                         "+ coincident (washer on counterbore floor, head on washer, nut on trap ceiling); roots: shank concentric in the "
                                         "lower half's bore (rotation locked as drawn) + collar-to-pocket distance; the collar's flat on the upper half's flat "
                                         "is checked (touching), not mated: as a mate it over-defined the assembly; outer blades: pin holes concentric + tongue-to-cheek "
                                         "distance + the pivot driver (Acik: angle mate; Katli_95: pad-on-facet coincident; Serbest: none); pivot stacks: "
                                         "concentric (rotation locked) + coincident face to face",
                               "faces_selected_by": "geometry (plane normal and offset, cylinder axis and radius), not by names"}},
        "configurations": {c: {"status": status(cf[c]["status"]), "largest_pose_error_deg": cf[c]["pose_error"]["largest_rotation_error_deg"],
                               "largest_pose_error_mm": cf[c]["pose_error"]["largest_translation_error_mm"]} for c in ("Acik", "Katli_95", "Serbest")},
        "free_pivot_check": {k: (round(v, 9) if isinstance(v, float) else v) for k, v in cf["Serbest"]["free_pivot_check"].items()},
        "tip": {"outer_blade_1_radius_mm": round(d["tip"]["outer_blade_1_radius_mm"], 4), "outer_blade_2_radius_mm": round(d["tip"]["outer_blade_2_radius_mm"], 4),
                "tip_to_tip_mm": round(d["tip"]["tip_to_tip_mm"], 4), "target_tip_to_tip_mm": d["tip"]["expected_tip_to_tip_mm"], "ok": d["tip"]["ok"]},
        "fold": {"configuration": "Katli_95", "design_stop_deg": d["fold"]["design_stop_deg"], "blades": fold,
                 "joint_agent_no_play": d["fold"]["joint_agent_no_play"]},
        "interference": {"settings": i["settings"], "Acik": interference(i["Acik"]), "Katli_95": interference(i["Katli_95"]),
                         "unexpected_count": i["unexpected_count"]},
        "mass": {"rotor_g": round(ms["before_reopen"]["Acik"]["mass_g"], 3),
                 "rotor_inertia_about_axis_kg_m2": ms["before_reopen"]["Acik"]["inertia_about_rotor_axis_kg_m2"],
                 "hub_agent_rotor_g": ms["before_reopen"]["hub_agent"]["rotor_g"], "hub_agent_inertia_kg_m2": ms["before_reopen"]["hub_agent"]["rotor_inertia_about_axis_kg_m2"],
                 "mass_ratio_to_hub_agent": round(ms["before_reopen"]["hub_agent"]["mass_ratio_solidworks_over_hub_agent"], 6),
                 "inertia_ratio_to_hub_agent": round(ms["before_reopen"]["hub_agent"]["inertia_ratio_solidworks_over_hub_agent"], 6),
                 "folded_inertia_about_axis_kg_m2": ms["before_reopen"]["Katli_95"]["inertia_about_rotor_axis_kg_m2"],
                 "method": ms["before_reopen"]["method"],
                 "checked_against_solidworks_assembly_at_1000_kg_m3": all(ms["before_reopen"][c]["check_against_solidworks_assembly_at_1000_kg_m3"]["ok"] for c in ("Acik", "Katli_95")),
                 "vs_R13_2": None if "vs_R13_2" not in ms["before_reopen"] else {
                     k: ms["before_reopen"]["vs_R13_2"][k] for k in ("R13_2_rotor_g", "difference_g", "expected_difference_g", "inertia_difference_kg_m2")}},
        "reopen": {"open_errors": d["reopen"]["open_errors"], "open_warnings": d["reopen"]["open_warnings"],
                   "configurations": {c: status(d["reopen"][c]["status"]) for c in ("Acik", "Katli_95", "Serbest")},
                   "largest_pose_change_deg": d["reopen"]["largest_pose_change_on_reopen"]["rotation_deg"],
                   "largest_pose_change_mm": d["reopen"]["largest_pose_change_on_reopen"]["translation_mm"],
                   "mass_change_g": d["reopen"]["mass_change_g"], "inertia_change_kg_m2": d["reopen"]["inertia_change_kg_m2"]},
        "step_export_reimport": {k: d["step_reimport"][k] for k in ("components_with_a_solid", "components_per_part_match", "largest_deviation_max_vs_native_max",
                                                                    "largest_deviation_default_vs_native_default", "largest_deviation_R13_route", "tolerance", "ok")}
                                | {"schema": d["step_export"]["schema"], "bound": reimport_bound(d), "bound_not_loosened": reimport_bound(d) <= BOUND},
        "volume_study": None if "volume_study" not in d else {
            "ratios_minus_one": {part: {k: v for k, v in row.items() if "__" in k} for part, row in d["volume_study"]["parts"].items()},
            "largest": d["volume_study"]["largest"], "bound": d["volume_study"]["bound"],
            "occ_export_over_source_within_bound": d["volume_study"]["occ_export_over_source_within_bound"],
            "sw_reimport_over_native_max_within_bound": d["volume_study"]["sw_reimport_over_native_max_within_bound"],
            "methods": d["volume_study"]["methods"], "hardware": hardware_volumes(d)},
        "r13_audit_item_again": {k: d["r13_reproduction"][k] for k in ("largest_deviation_R13_route", "largest_deviation_default_vs_default",
                                                                      "largest_deviation_max_vs_max", "audit_value")},
        "root_flat_on_flat": {k: {"plane_separation_mm": v["collar_flat_to_upper_flat_plane_separation_mm"], "mated": False,
                                  "why": v["why_not_a_mate"]} for k, v in d["root_flat_check"].items()},
        "occ_volumes": None if vol is None else {"method": vol["method"], "largest_export_over_source_deviation": vol["largest_export_over_source_deviation"],
                                                 "largest_export_over_source_deviation_without_eps": vol["largest_export_over_source_deviation_no_eps"]},
        "assembly_order_and_access": None if acc is None else {
            "sequence": acc["sequence"], "path_method": acc["path_method"], "tool_method": acc["tool_method"],
            "removal_paths": {k: {"clear": v["clear"], "blocked_by": (v["blocked"] or {}).get("by") and kind(v["blocked"]["by"]), "step_mm": v["step_mm"],
                                  "unresolved": len(v["unresolved"])} for k, v in acc["removal_paths"].items()},
            "tools": {k: {"clear": v["clear"], "blocked_by": sorted({kind(x) for x in v["hits"]})} for k, v in acc["tools"].items()},
            "tongue_free_in_plane_directions_deg_from_e1": {b: {pose: acc["tongue_in_plane_paths"][b][pose]["free_directions_deg"]
                                                                for pose in ("deployed", "folded_95_deg")}
                                                            for b in ("blade_1", "blade_2")},      # both blades required
            "carried_over_from_R13_2": sorted(k for k, v in {**acc["removal_paths"], **acc["tools"]}.items() if v.get("carried_over_from")),
            "vertical_assembly_blocked": {k: {kk: vv for kk, vv in v.items() if kk != "where"}
                                          for k, v in d.get("assembly_order_and_access", {}).get("vertical_assembly_blocked", {}).items()},
            "vertical_assembly_reading": d.get("assembly_order_and_access", {}).get("vertical_assembly_reading"),
            "undercut_job": None if "undercut_job" not in d.get("assembly_order_and_access", {}) else {
                "skipped": d["assembly_order_and_access"]["undercut_job"]["skipped"],
                "straight_lifts_clear": {k: v["clear"] for k, v in d["assembly_order_and_access"]["undercut_job"]["straight_lifts"].items()},
                "also_clear_in": d["assembly_order_and_access"]["undercut_job"]["also_clear_in"]}},
        "folding_dof": None if "katlanir" not in d else {
            "configuration": "Katlanir: one limit angle mate per blade between the open stop (0 deg) and the folded stop (95.000 deg)",
            "limit_mates": {k: {"limits_deg_between_the_two_faces": [round(v["angle_at_folded_stop_deg"], 4), round(v["angle_at_open_stop_deg"], 4)],
                                "read_back_is_limit_mate": v["read_back"].get("IsAdvancedMate")} for k, v in d["katlanir"]["limit_mates"].items()},
            "status_by_configuration": {c: status(v["status"]) for c, v in d["katlanir"]["status"].items()},
            "drag_tests": {k: [round(x, 4) for x in v["reached_deg"]] for k, v in d["katlanir"]["dof_tests"].items() if isinstance(v, dict) and "reached_deg" in v},
            "status_note": d["katlanir"]["dof_tests"].get("status_note")},
        "start_on_stop_test": None if "overshoot_test" not in d else {
            k: d["overshoot_test"][k] for k in ("start_deg", "after_one_outward_increment_deg", "after_force_rebuild_deg", "inside_after_force_rebuild")},
        "motion_sweep": None if "motion_sweep" not in d else {
            "steps": len(d["motion_sweep"]["steps"]), "angles": "0 to 89 deg by 1 deg, 90 to 95.000 deg by 0.1 deg, both blades together",
            "overlapping_steps": d["motion_sweep"]["overlapping_steps"], "steps_with_unexpected_touch": d["motion_sweep"]["steps_with_unexpected_touch"],
            "pad_on_facet_at_deg": d["motion_sweep"]["pad_on_facet_at"], "tail_on_wall_at_deg": d["motion_sweep"]["tail_on_wall_at"],
            "pair_sets_by_step_class": d["motion_sweep"].get("pair_sets_by_step_class"), "designed_touch_set": d["motion_sweep"].get("designed_touch_set"),
            "pivot_parts_clear_of_their_folding_blade_at_every_step": (None if not d["motion_sweep"].get("pivot_part_to_its_outer_blade_min_mm") else
                                                                       all(v["min_mm"] > 0 for v in d["motion_sweep"]["pivot_part_to_its_outer_blade_min_mm"].values())),
            "ok": d["motion_sweep"]["ok"]},
        "surface_comparison": None if "surface_comparison" not in d else {
            k: d["surface_comparison"][k] for k in ("overall_max_mm", "reverse_overall_max_mm", "by_group_max_mm", "groups", "carries_over_to_R13_3",
                                                     "volume_check", "export_release") if k in d["surface_comparison"]}
            | {"reverse_explained": "edge points only, within the exported edges' tolerance; interior points of every face within 1e-13 mm"
               if d["surface_comparison"].get("reverse_explained", {}).get("faces_over_1e-5_mm_interior") == 0 else None},
        "seating": None if "seating" not in d else seating(d["seating"]),
        "exploded_view": None if "explode" not in d else {"configuration": "Patlatilmis", "steps": [r["step"] for r in d["explode"]["steps"]],
                                                         "saved_view_reproduces_the_steps": d["explode"].get("largest_difference_from_the_steps_mm", 1.0) < 0.01},
        "video": None if "video" not in d else {k: d["video"][k] for k in ("file", "bytes", "sha256", "frames", "fps", "angles")} | {
            "codec": (d["video"].get("probe") or {}).get("streams", [{}])[0].get("codec_name"), "duration_s": (d["video"].get("probe") or {}).get("format", {}).get("duration")},
        "pack_and_go": None if "pack_and_go" not in d else {
            "ok": d["pack_and_go"]["ok"], "suffix": d["pack_and_go"].get("suffix"), "assembly": d["pack_and_go"].get("assembly"),
            "files": len(d["pack_and_go"]["file_list"]), "saved_state": d["pack_and_go"].get("saved_state", {}).get("configuration"),
            "reopen": {k: d["pack_and_go"]["reopen"].get(k) for k in ("open_errors", "open_warnings", "opened_configuration", "components",
                                                                      "files_referenced", "whats_wrong_after_force_rebuild", "status_matches_the_source")}
            | {"files_outside_the_folder": len(d["pack_and_go"]["reopen"].get("files_outside_the_folder", [])),
               "step_ap214": d["pack_and_go"]["reopen"].get("step", {}).get("schema_ap214")},
            "note": "reopened from a fresh local copy of the delivered folder with every folder holding the delivered file names out of reach; "
                    "SolidWorks does not resolve the package's references when it is opened directly from the WSL share"},
        "pictures": [Path(p).name for p in d.get("pictures", {}).get("files", [])], "pictures_note": "to scale, kept in the owner-private package",
        "failed_or_skipped": d["failed_or_skipped"], "superseded_failures": d.get("superseded_failures", []), "not_checked": d.get("not_checked", []),
    }
    text = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    if re.search(r"[A-Za-z]:\\\\|/home/|Users|outputs/private|PyFoldable_CAD", text):
        raise SystemExit("a machine or private path would be published")
    (HERE / "sw_R13B.json").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
