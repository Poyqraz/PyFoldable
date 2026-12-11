"""The committed records of the source-derived rotors carry no packed or open extent and no chord-scaled joint length.

Owner's instruction of 2026-12-08 (``reports/prototype_13in_20261118/joint_continuity_20261208/PRIVACY_AUDIT.md``): the
packed length is twice the hinge radius plus the joint's wall radius, and the wall radius is a published fraction of the
source blade's chord, so any of these values gives that chord back. The first-party template records are not covered.
"""
import json
import re
from pathlib import Path

P13 = Path(__file__).resolve().parents[2] / "reports/prototype_13in_20261118"
RECORDS = ("real_profile_20261202", "rotor_loads_20261203", "seat_retention_20261204", "profile_assembly_20261205", "fold_dynamics_20261205",
           "tip_fold_refinement_20261206", "joint_continuity_20261208", "joint_revision_study_20261209", "full_rotor_13in_20261209",
           "r13_closure_20261210")
FIRST_PARTY = ("B-h231-interface", "process_reference_ct4")
EXTENTS = {"box_xyz_mm", "plan_box_smallest_area_mm", "plan_area_mm2", "radius_about_axis_mm", "box_volume_cm3", "folded_length_mm", "folded_width_mm",
           "folded_length_fraction", "inner_part_length_mm", "outer_part_length_mm", "length_over_deployed", "circumscribed_diameter_mm", "longest_mm",
           "print_pose_size_mm"}
CHORD_SCALED = {"lap_radius_mm", "tab_radius_mm", "tail_reach_mm", "stop_contact_radius_mm", "stop_lever_mm", "tab_lever_mm", "zone_radius_mm",
                "knuckle_span_mm", "affected_span_mm",
                # second pass (already private by the earlier rule on chord-scaled lengths and blade part extents)
                "reach_mm", "margin_mm", "distance_from_pin_point_mm", "max_thickness_ratio", "smooth_deviation_mm", "affected_span_fraction",
                "layers_printed_of_layer_slots", "not_on_own_layers_or_bed_mm2_of_area", "support_path_between_the_slot_faces_mm",
                "apex_mm"}                                                      # the bite's rounded root: a point on the lap circle
POSITIONS = {"at_mm", "at_in_plane_mm", "at_across_mm", "at_of_in_plane_max_mm", "pressure_centroid_mm", "s_mm"}      # of a contact summary: places in the joint


def _keys(x, under=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield k, v, under
            yield from _keys(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from _keys(v, under)


def test_source_derived_records_publish_no_extent_and_no_chord_scaled_length():
    files = [p for r in RECORDS for p in sorted((P13 / r).rglob("*.json")) if not any(n in p.parts for n in FIRST_PARTY)]
    assert len(files) > 50                                           # the records are there: an empty glob would pass everything
    found = []
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        if doc.get("kind") == "pyfoldable.prototype.contact_summary/3":
            found += [f"{p.relative_to(P13)}: {key}" for key, _, _ in _keys(doc) if key in POSITIONS]
            found += [f"{p.relative_to(P13)}: probe {q}" for q in doc["probes"] if set(q) - {"name", "body", "what"} or re.search(r"radius [0-9.]+", q["what"])]
        if doc.get("kind") == "pyfoldable.prototype.candidate_contact_summary/1":       # the earlier summary: the place of a governing peak
            found += [f"{p.relative_to(P13)}: governing.at_mm" for r in doc["runs"] if "at_mm" in (r.get("governing") or {})]
        for key, value, under in _keys(doc):
            numbers = isinstance(value, (int, float, list, dict)) and not isinstance(value, bool)
            if (key in EXTENTS | CHORD_SCALED and numbers) or (under == "envelope_mm" and isinstance(value, list)) \
                    or (under.startswith("folded_envelope") and key not in ("fold_deg", "deployed_diameter_mm")):
                found.append(f"{p.relative_to(P13)}: {under + '.' if under else ''}{key}")
    assert not found, found[:20]


def test_the_r13b_closure_record_is_scanned_and_keeps_the_root_places_private():
    """R13B's record is all there (the scan above reads it), and no key of the private hub record that holds a place (the root
    axis, centres of mass, the root's stations along its axis) is published. Key names only: derivable values are the next tests'.
    (The radial lever of the outer blade's centre of mass is not private in the current tree: R13's archived record, left
    unchanged as issued, still contains values that give it, and earlier commits keep R13B's exact rows. By the owner's
    decision of 2026-12-11 R13B's new rows add no exact value: pull-outs and joint rows are ranges.)"""
    rec = P13 / "r13_closure_20261210"
    assert {"hub_R13B.json", "fold_end_R13B.json", "surface_R13.json", "sw_R13B.json", "slicer_summary_R13B.json"} <= {p.name for p in rec.glob("*.json")}
    assert list((rec / "candidates").rglob("motion.json"))
    private = {"axis_xz_mm", "airfoil_inboard_end_y_mm", "y_grip_end_mm", "y_pocket_mm", "rotor_cg_mm", "cg_mm", "outer_cg_mm",
               "audit_partial_correction_n", "outer_at_own_cg_same_convention_n"}
    found = [f"{p.relative_to(rec)}: {k}" for p in sorted(rec.rglob("*.json")) for k, _, _ in _keys(json.loads(p.read_text(encoding="utf-8"))) if k in private]
    assert not found, found


def test_the_r13b_hub_record_gives_root_dependent_distances_only_as_bands():
    """The root inside the hub is source-derived (a taper of the first station's chord) and sits on a private, eccentric axis.
    An exact distance from the hub to it, the clear range of the bolt pattern or the first-contact pitch angle (beside the
    published clearance) gives its extent or place back: bands or verdicts only. First-party walls stay exact: the hardware to
    the rim, and the vertical covers over the collar, its flat and the shank."""
    doc = json.loads((P13 / "r13_closure_20261210/hub_R13B.json").read_text(encoding="utf-8"))
    for side in ("before", "after"):              # every probe table: even a "first-party" feature's minimum lies at a grid
        for table in ("smallest_cover_by_feature_mm", "smallest_rim_wall_by_feature_mm", "smallest_wall_by_feature_mm"):  # line or
            bad = {k: v for k, v in doc[side][table].items() if not isinstance(v, str)}       # beside a part placed on the root's axis
            assert not bad, (side, table, bad)
    a, t = doc["after"], doc["tolerance_and_contact_stack"]
    assert t["airfoil_first_contact_deg"] and all(isinstance(v, str) for v in t["airfoil_first_contact_deg"].values())
    assert "pair_angle_ranges_with_the_wall_deg" not in doc["hardware"]
    assert isinstance(a["hardware_to_root_cavities_mm"], str) and all(isinstance(v, str) for v in a["hardware_to_opened_root_cavity_mm"].values())
    assert not [k for k in a if "lines_below" in k or "points_below" in k]          # counts beside the probes' spacing give lengths
    # the owner's decision of 2026-12-11: exact load rows stay private (beside the archived row and the masses, the pull-out gives
    # the outer blade's centre-of-mass lever back); every row of every speed is a range or a verdict
    rows = doc["loads"]["rows"]
    assert rows and not [(rpm, k, v) for rpm, r in rows.items() for k, v in r.items() if not isinstance(v, str)]
    # the joint's cheek rows with the pivot hardware: bands, and no exact joint row quoted in the text beside them
    jc = doc["loads"]["joint_cheeks_with_the_pivot_hardware"]
    assert jc["rows"] and not [(rpm, k, v) for rpm, r in jc["rows"].items() for k, v in r.items() if not isinstance(v, str)]
    assert not re.search(r"\d\.\d\d", jc["why"]), jc["why"]


def test_the_exact_r13b_load_rows_appear_in_no_public_text():
    """Where the owner-private hub record exists (not in CI): no exact pull-out of R13B (any speed, either section) and no exact
    joint cheek row with the pivot hardware appears in the public README, the erratum or the record's JSON."""
    import pytest
    hub = Path(__file__).resolve().parents[2] / "outputs/private/r13_closure_20261210/R13B/hub/hub_private.json"
    if not hub.exists():
        pytest.skip("the owner-private record is not on this machine")
    loads = json.loads(hub.read_text(encoding="utf-8"))["loads"]
    exact = {f"{r[sec]['pull_out_n']:.{n}f}" for r in loads["rows"].values() for sec in ("collar_shoulder", "hub_rim_exit") for n in (1, 2)}
    # the cheek-bearing rows and the factor (the net-section rows are small, common numbers: seam data in the surface record
    # shares their digits by chance)
    exact |= {f"{r[k]:.3f}" for r in (loads.get("joint_with_pivot") or {}).values()
              for k in ("bearing_cheeks", "cheek_root_upper_bound", "cheek_force_factor")}
    rec = P13 / "r13_closure_20261210"
    text = "\n".join(p.read_text(encoding="utf-8") for p in [rec / "README.md", P13 / "full_rotor_13in_20261209/ERRATUM_20261210.md", *sorted(rec.glob("*.json"))])
    assert not [s for s in exact if re.search(rf"(?<![\d.]){re.escape(s)}(?![\d])", text)]


def test_withheld_r13b_values_do_not_appear_in_its_public_text():
    """Where the owner-private records exist (not in CI): the exact values they keep (root axis, hub-to-root walls, the pitch
    and no-pad contact angles) appear nowhere in R13B's public README, the erratum, or its hub and fold-end records."""
    import math
    import pytest
    priv = Path(__file__).resolve().parents[2] / "outputs/private/r13_closure_20261210"
    hub, fold = priv / "R13B/hub/hub_private.json", priv / "fold_end_R13B_private.json"
    if not (hub.exists() and fold.exists()):
        pytest.skip("the owner-private records are not on this machine")
    h, f = json.loads(hub.read_text(encoding="utf-8")), json.loads(fold.read_text(encoding="utf-8"))
    m = h["measured"]
    values = [*h["axis_xz_mm"], h["pattern"]["wall_mm"], *(v["wall_mm"] for v in m["opened_cavity_hardware_wall"].values()),
              *(v["deg"] for v in m["pitch_first_airfoil_contact_deg"].values() if isinstance(v, dict) and v.get("deg")),
              f["incidental_contact"]["first_contact_deg"]]
    rec = P13 / "r13_closure_20261210"
    text = "\n".join(p.read_text(encoding="utf-8") for p in (rec / "README.md", rec / "hub_R13B.json", rec / "fold_end_R13B.json",
                                                              P13 / "full_rotor_13in_20261209/ERRATUM_20261210.md"))
    found = []
    for v in values:
        for s in {f"{math.floor(abs(v) * 100) / 100:.2f}", f"{math.ceil(abs(v) * 100) / 100:.2f}", f"{abs(v):.3f}", f"{abs(v):.4f}"}:
            if re.search(rf"(?<![\d.]){re.escape(s)}(?![\d])", text):
                found.append((v, s))
    assert not found, found


def test_the_generators_public_forms_drop_what_the_private_records_keep():
    """``candidate.withhold`` on a record shaped like the private one: the sizes go, identities, angles and flags stay."""
    import sys
    sys.path.insert(0, str(P13 / "real_profile_20261202/tools"))
    import candidate
    full = {"note": "Kept: masses, motion and envelope", "identity": {"name": "S-test"}, "spec": {"tongue_mm": 2.0, "lap_radius_mm": 30.0},
            "sweep": {"clear_to_deg": 87.0, "stop_engages": True, "stop_contact_radius_mm": 31.0},
            "loads": {"own": {"centrifugal": {"stop_lever_mm": 31.0, "pin_force_inplane_n": 80.0}, "aero_resultant": {"from_radius_mm": 260.0}}},
            "folded_envelope_solids": {"fold_deg": 87.0, "length_mm": 500.0, "width_mm": 170.0, "height_mm": 30.0, "deployed_diameter_mm": 660.4,
                                       "length_over_deployed": 0.76},
            "print_fit": {"parts": {"inner": {"longest_mm": 230.0, "fits_axis_with_brim": True}}},
            "rotor_reach": {"reach_mm": 100.0, "within_reach": [], "bodies": {"hub": {"distance_from_pin_point_mm": 200.0, "out_of_reach": True, "margin_mm": 98.0}}},
            "surface": {"skin": "blended", "smooth_deviation_mm": 2.0, "max_thickness_ratio": 0.2, "thickness_at_pin_mm": 6.1}}
    out = candidate.withhold(json.loads(json.dumps(full)))
    assert out["folded_envelope_solids"] == {"fold_deg": 87.0, "deployed_diameter_mm": 660.4}
    assert out["spec"] == {"tongue_mm": 2.0} and out["sweep"] == {"clear_to_deg": 87.0, "stop_engages": True}
    assert out["loads"]["own"] == {"centrifugal": {"pin_force_inplane_n": 80.0}, "aero_resultant": {}}
    assert out["print_fit"]["parts"]["inner"] == {"fits_axis_with_brim": True} and out["identity"] == full["identity"]
    assert "lap_radius_mm (at any depth)" in out["withheld"]["keys"] and "envelope" not in out["note"]
    assert out["rotor_reach"] == {"within_reach": [], "bodies": {"hub": {"out_of_reach": True}}}
    assert out["surface"] == {"skin": "blended", "thickness_at_pin_mm": 6.1}        # the knuckle's own thickness is a first-party choice


def test_a_contact_summary_of_a_source_derived_specimen_keeps_no_place_in_the_joint():
    """``summary.public``: probe names, stresses and verdicts stay; places, the quoted tab radius and the path's length go."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rotor_summary_tool", P13 / "rotor_loads_20261203/tools/summary.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    full = {"probes": [{"name": "tail_root_low", "body": "tongue", "at_mm": [-6.0, -15.0], "radius_mm": 1.0,
                        "what": "corner where the flank leaves the tab circle (radius 16.16 mm); the path crosses the tail root"}],
            "runs": [{"label": "rotor", "sharing": {"stop": {"force_n": [1.0, 2.0, 0.0], "pressure_centroid_mm": [0.0, -30.0, 0.0]}},
                      "utilisation": {"governing": {"mpa": 9.0, "zone": "tail_root", "at_mm": [-6.0, -15.0, 1.0]}},
                      "probes": {"tail_root_low": {"s_in_plane_max": 9.0, "at_of_in_plane_max_mm": [-6.0, -15.0, 1.0],
                                                   "path": {"s_mm": [0.0, 3.0, 12.0], "s_in_plane_mpa": [9.0, 2.0, 0.0]}}}}]}
    out = tool.public(json.loads(json.dumps(full)))
    assert out["probes"] == [{"name": "tail_root_low", "body": "tongue", "what": "corner where the flank leaves the tab circle; the path crosses the tail root"}]
    run = out["runs"][0]
    assert run["sharing"]["stop"] == {"force_n": [1.0, 2.0, 0.0]} and run["utilisation"]["governing"] == {"mpa": 9.0, "zone": "tail_root"}
    assert run["probes"]["tail_root_low"] == {"s_in_plane_max": 9.0, "path": {"s_in_plane_mpa": [9.0, 2.0, 0.0], "s_over_length": [0.0, 0.25, 1.0]}}
    assert "pressure_centroid_mm (at any depth)" in out["withheld"]["keys"]


def test_the_tail_root_figures_are_drawn_without_a_length_of_the_joint():
    """Text level: the tool that draws ``fig_tongue_plan.png`` and ``fig_root_paths.png`` normalises both and annotates no radius."""
    src = (P13 / "rotor_loads_20261203/tools/write_report.py").read_text(encoding="utf-8")
    figures = src[src.index("# ---- figures"):]
    assert 'set_xlabel("x / lap radius' in figures and 'set_ylabel("y / lap radius' in figures and "share of the sampled path" in figures
    assert "[mm]" not in figures and "{R:" not in figures and "{Rt" not in figures and "root width {" not in figures
    assert 'p["at_mm"]' not in figures and "/ Rt" in figures and "not drawn to scale" in figures       # probe places only in lap radii; the public hole not to scale
