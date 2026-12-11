"""Path-free public summary of R13B's private slicing record (``outputs/private/r13_closure_20261210/slicer/R13B_full/``:
slicing_record.json, inspection_<MAT>.json, reopen_detail_<MAT>.json, blades_against_v1.json, inner_blade_mesh_identity.json, written by
the private pipeline ``slicer/tools/``; the island-fix trials in ``slicer/trials/alternatives.json``). Adapted from
``full_rotor_13in_20261209/tools/slicer_public.py``. Publishes profiles, local settings, slicer time and mass estimates, counts,
ratios, verdicts and first-party hub values. Readings of the source-derived blades (and of the hub's root cavity) appear only as
shares and as verdicts against a stated tolerance: no part extents, areas, lengths, placements, plate layer count, joint positions,
chord-scaled lengths or machine paths.

    ./venv/bin/python reports/prototype_13in_20261118/r13_closure_20261210/tools/slicer_public.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parents[2] / "outputs/private/r13_closure_20261210/slicer"
PREVIOUS = "R13B_full_v2_R13_blade_meshes"                         # the slicing this one replaces (R13's blade meshes)
R = 4


def rnd(x, n=R):
    if isinstance(x, float):
        return round(x, n)
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, list):
        return [rnd(v, n) for v in x]
    return x


def main():
    d = json.loads((SRC / "R13B_full/slicing_record.json").read_text(encoding="utf-8"))
    alt = json.loads((SRC / "trials/alternatives.json").read_text(encoding="utf-8"))
    bl = json.loads((SRC / f"R13B_full/blades_against_{PREVIOUS}.json").read_text(encoding="utf-8"))
    mi = json.loads((SRC / "R13B_full/inner_blade_mesh_identity.json").read_text(encoding="utf-8"))["comparisons"]
    sf = json.loads((SRC / "R13B_full/geometry_check/ic_kanat_kok_slot_face_deviation.json").read_text(encoding="utf-8"))
    mats, insp = {}, {}
    for m, md in d["materials"].items():
        p = md["plates"]["1"]
        e, r = p["estimates_by_the_slicer"], p["reopen"]
        ins = json.loads((SRC / f"R13B_full/inspection_{m}.json").read_text(encoding="utf-8"))
        rd = json.loads((SRC / f"R13B_full/reopen_detail_{m}.json").read_text(encoding="utf-8"))["1"]
        insp[m] = ins
        far = lambda g: max(o["order_free_bead_comparison"][g]["share_of_saved_bead_points_farther_than_0.05mm_from_any_reopened_bead"]  # noqa: E731
                            for o in rd["objects"].values() if g in o["order_free_bead_comparison"])
        fl = r["filament_length_mm"]
        mats[m] = {"filament_profile": md["filament_profile"], "project": Path(p["project"]).name, "project_sha256": p["project_sha256"], "slicer_warning": p["slicer_warning"],
                   "estimate_time": e["time_text"], "estimate_filament_mass_g": e["filament_mass_g"], "estimate_support_and_raft_mass_g": p["support"]["filament_g"],
                   "reopen": {"fresh_slicer_process": r["fresh_slicer_process"], "settings_keys_that_differ": len(r["settings_keys_that_differ"]),
                              "time_estimate_equal": r["time_text"][0] == r["time_text"][1], "filament_estimate_change_share": abs(fl[1] - fl[0]) / fl[0],
                              "same_toolpaths": r["reopens_and_slices_to_the_same_toolpaths"], "mesh_moved": max(o["mesh_vertex_move_max_mm"] for o in rd["objects"].values()) > 0,
                              "model_bead_points_farther_than_0.05mm_share_max_per_object": far("model"), "support_bead_points_farther_than_0.05mm_share_max_per_object": far("support"),
                              "reopened_project_sha256": r["reopened_project_sha256"]}}
    P = insp["PLA"]
    i1 = next(k for k in P["stop_facet_height"])
    isl = alt["islands"]
    base, chosen = isl["TI_base"], isl["TP_r3"]
    islands = {"chosen": "3-layer raft under the two inner blades only (per-object raft_layers 3; the blades' layers stay on the plate's 0.2 mm grid)",
               "compared": {k: {"what": re.sub(r" \(two 0\.1 mm layers at object z [^)]*\)", " (two 0.1 mm layers at the stop facet)", v["what"]), "islands_joined_to_brim_bead_bodies_touching": v["islands_and_brim_one_region_bead_bodies_touching"],
                                "raft_one_piece": (v.get("raft_first_layer_pieces") == 1) if v.get("raft_first_layer_pieces") is not None else None,
                                "blade_beads_printed_on_the_brim": v["blade_beads_printed_on_the_brim_mm"] > 0,
                                "support_and_raft_mass_g_on_the_trial_plate": v["support_and_raft_filament_g"], "estimate_time_s_on_the_trial_plate": v["estimate_time_s_total"]}
                            for k, v in isl.items() if k not in ("turn_scan_geometry_only", "TP_hr")},
               "raft_3_layers_per_inner_blade_against_no_raft": chosen["raft_3_layers_against_TP_hr_per_inner_blade"],
               "in_plane_turns_geometry_only": "turns of -3 to +3 deg about the pin axis keep 1-2 small islands, move them into the leading edge and tilt the stop facet by up to 3.2 deg: rejected",
               "modelled_feet": "not built: no non-aerodynamic, non-functional zone lies beside the islands (the whole bed contact is the leading edge)",
               "finding_on_R13": "the R13 8 mm brim already lies under the inner blades' leading edge (blade beads printed on brim beads); the raft removes that contact",
               "raft_removal": "the raft touches the blade only at the leading-edge nose islands (through the 0.2 mm interface gap) and through the support columns; peel after the support; the nose strip then has a support-side finish instead of a plate finish (dress lightly, no roughness value claimed)"}
    facet = {m: {"printed_at_the_drawn_height_within_0.01mm_median_and_p95": all(abs(x) < 0.01 for x in insp[m]["stop_facet_height"][i1]["printed_minus_cad_mm_median_p95_max"][:2]),
                 "share_formed_by_a_wall_bead": insp[m]["faces"]["stop_facet_inner_blade"]["share_formed_by_a_wall_bead"]} for m in insp}
    if not 0 < base["stop_facet_printed_minus_drawn_mm_median"] < 0.1:          # the R13 verdict below (> 0: printed surface inside the part)
        raise SystemExit("the R13 facet reading no longer supports the published verdict")
    def bands(c):                                                    # tessellation deviation as verdicts only
        return {"within_0.05mm_everywhere": c["two_way_max_mm"] <= 0.05, "within_0.1mm_everywhere": c["two_way_max_mm"] <= 0.1, "within_0.25mm_everywhere": c["two_way_max_mm"] <= 0.25,
                "within_0.05mm_on_99_percent_of_the_surface": c["two_way_p99_mm_larger_direction"] <= 0.05,
                "within_0.15mm_on_99_percent_of_the_surface": c["two_way_p99_mm_larger_direction"] <= 0.15}

    def faces(key, mesh_tag):                                        # the inner blade's functional faces, and the slot faces' outline band
        c = mi[key]
        return {"functional_surfaces_within_0.05mm": sum(c["functional_surface_area_above_0.05mm_mm2"]) == 0,
                "slot_face_outline_within_0.05mm": sf[f"{mesh_tag}__reference_slot_face_samples"]["deviation_mm_max"] <= 0.05}
    mesh = {"method": "exact closest-triangle search on area-weighted samples (print meshes at every triangle's vertices, edge midpoints and centroid) against a reference export of the same STEP at 0.003 mm / 0.015 rad, whose own sag against the exact solid was sampled at under 0.015 mm",
            "blade_meshes": "the R13B print kit's: R13's unchanged solids exported at 0.005 mm / 0.05 rad; they replace R13's 0.01 mm / 0.1 rad meshes",
            "functional_surfaces": "slot faces, stop facet, pin bores, root shank and collar",
            "inner_blade_print_mesh_against_its_step": {**bands(mi["ic_kanat_kok_print_stl_vs_step_reference"]), **faces("ic_kanat_kok_print_stl_vs_step_reference", "inner_print_stl")},
            "outer_blade_print_mesh_against_its_step": bands(mi["dis_kanat_print_stl_vs_step_reference"]),
            "replaced_R13_meshes_against_the_step": {"inner": {**bands(mi["ic_kanat_kok_R13_print_stl_vs_step_reference"]),
                                                               **faces("ic_kanat_kok_R13_print_stl_vs_step_reference", "inner_R13_print_stl")},
                                                     "outer": bands(mi["dis_kanat_R13_print_stl_vs_step_reference"])},
            "reference_note": "the earlier summary measured R13's meshes against a coarser tessellation of the STEP; against this reference its verdicts hold"}
    two = lambda o, g: max(o[g]["share_farther_than_0.05mm"], o[g + "_b_to_a"]["share_farther_than_0.05mm"])   # noqa: E731  both directions
    pa = bl["pla_against_asa_this_run"].values()
    settings = bl["settings_equal"]
    blades = {"same_poses_aids_and_settings": all(all(x for k, x in s.items() if k != "sha256") for s in settings.values()),
              "blade_meshes_replaced": not any(settings[p]["sha256"] for p in ("ic_kanat_kok", "dis_kanat")),
              "hub_meshes_unchanged": all(settings[p]["sha256"] for p in ("gobek_alt", "gobek_ust")),
              "placements_moved_less_than_0.05mm": max(abs(x) for v in bl["placement_shift_mm_x_y"].values() for x in v) < 0.05,
              **{m: {"model_bead_points_farther_than_0.05mm_share_max_both_ways": max(two(o, "model_beads") for k, o in v["objects"].items() if not k.startswith("gobek")),
                     "support_bead_points_farther_than_0.05mm_share_max_both_ways": max(two(o, "support_beads") for k, o in v["objects"].items() if not k.startswith("gobek") and o["support_beads"]),
                     "hub_model_bead_points_farther_than_0.05mm_share_max_both_ways": max(two(o, "model_beads") for k, o in v["objects"].items() if k.startswith("gobek")),
                     "hub_readings_that_differ": len(v["hub_readings_that_differ"]), "hub_readings_compared": v["hub_readings_compared"]}
                 for m, v in bl["materials"].items()},
              "this_run_pla_against_asa_support_bead_points_farther_than_0.05mm_share_max_both_ways": max(
                  max(o["support_pla_to_asa"]["share_farther_than_0.05mm"], o["support_asa_to_pla"]["share_farther_than_0.05mm"]) for o in pa)}
    tip = {m: {k: {q: insp[m]["tip"][k][q] for q in ("filled_by_deposited_lines", "intended_closing", "genuine_unfilled_core_gap_between_perimeter_lines", "under_filled_one_line_or_none")}
               for k in ("last_10mm", "end_region_0.45_to_3mm", "last_3mm")} for m in insp}
    tp = P["tongue_probes"]["tongue_plate_around_the_bore"]
    hubs = {}
    for m, ins in insp.items():
        for h, r in ins.get("hubs", {}).items():
            o = r["pocket_openings"]
            hubs.setdefault(h.split("__")[0], {})[m] = {
                "pocket": r["pocket_kind"], "pockets": r["pockets_found"], "support_path_mm": r["support_path_mm"],
                "first_layer_opening_printed_minus_drawn_mm_min_max": [min(q["first_layer"]["printed_minus_drawn_width_mm_min_median_max"][0] for q in o), max(q["first_layer"]["printed_minus_drawn_width_mm_min_median_max"][2] for q in o)],
                "opening_above_the_first_layer_printed_minus_drawn_mm_min_max": [min(q["second_layer"]["printed_minus_drawn_width_mm_min_median_max"][0] for q in o), max(q["second_layer"]["printed_minus_drawn_width_mm_min_median_max"][2] for q in o)],
                "ceiling_first_layer_bridge_covered_share_min": min(c["layers"][0]["covered_share"] for c in r["pocket_ceilings"] if c),
                "ceiling_first_layer_features": sorted(set(f for c in r["pocket_ceilings"] if c for f in c["layers"][0]["bead_path_mm_by_feature"])),
                "socket_printed_minus_drawn_mm_p05_median_p95": {re.sub(r"_r[0-9.]+$|_y[0-9.]+_y[0-9.]+$", "", k): v["printed_minus_drawn_along_the_normal_mm_p05_median_p95"] for k, v in r["socket_profile"].items() if v},
                "collar_pocket_axial_clearance_per_side_mm_median": r["collar_pocket_length"]["axial_clearance_per_side_against_a_2.5mm_collar_mm_min_median_max"][1] if r["collar_pocket_length"] else None,
                "printed_height_equals_drawn": abs(r["top_z_printed_mm"] - r["drawn_height_mm"]) < 1e-3, "layers": r["layers"],
                "rim_wall_lines_across": sorted({k for w in r["rim_wall_beside_pockets"] if w for k in w["lines_across_counts"]}),
                "rim_wall_share_covered_min": min(w["share_covered_0.9"] for w in r["rim_wall_beside_pockets"] if w),
                "cover_under_collar_layers": r["cover_under_the_collar_pockets"]["layers_per_root"], "cover_features": sorted(set(f for x in r["cover_under_the_collar_pockets"]["rows"] for f in x["features"])),
                "cover_min_covered_share": r["cover_under_the_collar_pockets"]["min_covered_share"],
                "slivers_under_0.15mm_printed_share": r["slivers_and_loose_islands"]["share_of_it_under_bead_bodies"],
                "small_separate_bead_islands": r["slivers_and_loose_islands"]["small_separate_bead_islands_under_1mm2"],
                "pockets_with_a_sacrificial_membrane": sum(1 for c in r["pocket_ceilings"] if c and c["layers"][0]["membrane_over_the_hole_covered_share"] > 0.99),
                "rim_wall_longest_uncovered_run_mm_max": max(w["longest_uncovered_run_mm_max"] for w in r["rim_wall_beside_pockets"] if w),
                "overhanging_faces_outside_the_pocket_ceilings": r["drawn_down_facing_area_mm2"]["elsewhere_root_cavity_included"] > 0.05,
                "support_in_the_pockets_sockets_or_root_cavity": r["support_path_inside_the_outer_circle_any_object_mm"] > 0,
                "root_cavity_mouth_in_the_rim": {"feather_edges_under_0.15mm_printed_share": r["root_cavity_at_the_rim"]["share_of_the_drawn_thin_lt_0.15_mm_under_bead_bodies"],
                                                 "bead_islands_apart_from_the_layer": len(r["root_cavity_at_the_rim"]["bead_islands_apart_from_the_main_body"]),
                                                 "bead_islands_share_on_the_layer_below_min": min((q["share_on_the_layer_below"] for q in r["root_cavity_at_the_rim"]["bead_islands_apart_from_the_main_body"]
                                                                                                   if q["share_on_the_layer_below"] is not None), default=None),
                                                 "extrusion_runs_under_1mm": len(r["root_cavity_at_the_rim"]["extrusion_runs_shorter_than_1.0mm"]),
                                                 "extrusion_runs_under_1mm_all_under_0.5mm": all(q["length_mm"] < 0.5 for q in r["root_cavity_at_the_rim"]["extrusion_runs_shorter_than_1.0mm"])}}
    out = {"schema": "pyfoldable.prototype.slicer_summary_public/1", "physical_qualification": False, "key": d["key"], "status": d["status"],
           "slicer": re.sub(r" \([^)]*\)$", "", d["slicer"]), "profiles": d["profiles"], "declared_strategy": d["declared_strategy"], "plate_count": d["plate_count"],
           "parts": {k: {"copies": v["copies"], "pose": v["pose_label"], "scale": v["scale"], "object_settings": v["object_settings"],
                         "height_ranges": [{"layer_height_mm": float(h["layer_height"]), "where": "a short range of 0.1 mm layers at the stop facet's height"} for h in v["height_ranges_bed_z"]],
                         "modifier_volumes": [{"name": q["name"], "subtype": q["subtype"], "settings": q.get("settings", {})} for q in v["volumes"]]} for k, v in d["parts"].items()},
           "supersedes": ["the slicing with R13's blade meshes (they sag up to about 0.16 mm against the exact solid); kept privately as evidence",
                          "before it, the first full slicing with the first hub halves (their airfoil cavity blocked straight assembly); kept privately as evidence"],
           "blade_meshes": mesh, "against_the_previous_slicing": blades,
           "materials": mats,
           "island_fix": islands,
           "stop_facet": {"R13": "printed deeper than drawn, by part of one 0.2 mm layer (median under 0.1 mm)", "R13B": facet},
           "tip": {"R13_core_gap_last_10mm_and_end_region": [0.0067, 0.0372], "R13B": tip,
                   "side_effect": "the tip modifier's inboard face is a region boundary: a pair of internal outer walls crosses the blade there, with a seam line on the skin; coverage across it equals the unmodified blade"},
           "tongue_1_6_mm": {"probes_with_4_wall_lines_share": tp["lines_across_counts"].get("4", 0) / sum(tp["lines_across_counts"].values()),
                             "features_crossed": sorted(tp["share_of_probes_crossing_each_feature"]), "covered_0.9_share": tp["share_covered_0.9"],
                             "note": "toolpath occupancy only; no strength is claimed from it"},
           "joint_toolpaths": "tongue, cheeks, bores and sliding faces keep R13's pose and its layers above the facet",
           "joint_faces_wall_formed_share_change_max_against_the_previous_slicing": max(
               (abs(v[0] - v[1]) for mm in bl["materials"].values() for k, v in mm["inspection_readings_that_differ"].items()
                if k.startswith("faces.") and k.endswith("share_formed_by_a_wall_bead") and all(isinstance(x, (int, float)) for x in v)), default=0.0),
           "hub_halves": hubs,
           "limits": ["slicer estimates and toolpath readings, not measurements", "build plate assumed (Textured PEI), filament grade unknown, generic profiles",
                      "no roughness, sag or shrinkage value is derived from G-code", "the reopened projects slice to the same settings but not bit-identical toolpaths",
                      "nothing printed or sent"]}
    text = json.dumps(rnd(out), indent=1) + "\n"
    if re.search(r"[A-Za-z]:\\\\|/home/|Users|outputs/private", text):          # a real check: survives python -O
        raise SystemExit("a machine path would be published")
    (HERE / "slicer_summary_R13B.json").write_text(text, encoding="utf-8", newline="\n")
    print({m: (v["estimate_time"], v["estimate_filament_mass_g"]) for m, v in mats.items()})


if __name__ == "__main__":
    main()
