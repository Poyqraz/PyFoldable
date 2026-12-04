"""Load transfer, case identity and summary rules of the rotor-equivalent contact model (no solver, no CAD)."""
import numpy as np
import pytest

from pyfoldable.prototype import rotor_fe as rf

E = np.eye(3)
FRAME = {"P": [10.0, 200.0, 1.0], "e1": [1.0, 0.0, 0.0], "e2": [0.0, 1.0, 0.0], "n": [0.0, 0.0, 1.0]}
SCALES = {"force_scale_n": 86.0, "moment_scale_nmm": 300.0}


def load(cf_f, cf_m, a_f, a_m):
    return {"cf_force_vector_n": cf_f, "cf_moment_about_pin_nmm": cf_m, "aero_force_n": a_f, "aero_moment_about_pin_nmm": a_m, "rpm": 1751.0}


def test_a_pure_force_at_the_origin_has_no_moment_there_and_a_lever_arm_moment_elsewhere():
    w = rf.wrench([0.0, 86.0, 0.0])
    assert w.tolist() == [0.0, 86.0, 0.0, 0.0, 0.0, 0.0]
    q = rf.about(w, [0.0, 0.0, 0.0], [5.0, 0.0, 0.0])          # the same loading taken about a second point
    assert q[:3].tolist() == [0.0, 86.0, 0.0] and q[3:].tolist() == [0.0, 0.0, -430.0]       # (O - Q) x F = (-5, 0, 0) x (0, 86, 0)


def test_a_pure_moment_is_the_same_about_every_point():
    w = rf.wrench([0.0, 0.0, 0.0], moment=[250.0, -6.0, -258.0], at=[3.0, 40.0, 1.0])
    assert np.allclose(rf.about(w, [0.0, 0.0, 0.0], [7.0, -2.0, 9.0]), w)


def test_a_mixed_off_axis_resultant_survives_the_transfer_to_a_pilot_and_back():
    intended = np.array([4.5, 85.9, -6.3, 248.0, -5.7, -258.0])
    pilot = [1.5, 44.0, 0.4]
    f, m = rf.pilot_load(intended, [0.0, 0.0, 0.0], pilot)
    back = rf.wrench(f, moment=m, at=pilot)
    assert np.allclose(back, intended, atol=1e-9)
    assert rf.compare(intended, back, **SCALES)["ok"]
    # and about a second point, where the moment translation term is not zero
    q = [3.0, -20.0, 2.0]
    assert np.allclose(rf.about(back, [0.0, 0.0, 0.0], q), rf.about(intended, [0.0, 0.0, 0.0], q), atol=1e-9)
    assert not np.allclose(rf.about(intended, [0.0, 0.0, 0.0], q)[3:], intended[3:])


def test_nodal_forces_are_summed_with_their_lever_arms():
    pts = np.array([[0.0, 50.0, -1.0], [0.0, 50.0, 1.0], [2.0, 52.0, 0.0]])
    fs = np.array([[1.0, 10.0, 0.0], [-1.0, 10.0, 0.0], [0.0, 5.0, 3.0]])
    w = rf.resultant(pts, fs)
    assert np.allclose(w[:3], [0.0, 25.0, 3.0])
    assert np.allclose(w[3:], sum(np.cross(p, f) for p, f in zip(pts, fs)))
    assert np.allclose(rf.resultant(pts, fs, about=[1.0, 1.0, 1.0]), rf.about(w, [0.0, 0.0, 0.0], [1.0, 1.0, 1.0]))


def test_the_external_resultant_is_the_blade_loads_not_the_balanced_pin_reaction():
    ld = load([0.0, 80.0, 0.0], [240.0, 0.0, -250.0], [4.5, 0.0, 6.3], [8.0, -5.7, -8.0])
    out = rf.external_wrench(ld, FRAME)
    assert np.allclose(out["components"], [4.5, 80.0, 6.3, 248.0, -5.7, -258.0])
    assert np.allclose(np.array(out["parts"]["centrifugal"]) + np.array(out["parts"]["aerodynamic"]), out["components"])
    assert out["about"] == "pin point P" and out["units"] == ["N", "N", "N", "N.mm", "N.mm", "N.mm"]
    # a tilted frame: components follow the axes, the vectors do not change
    a = np.radians(20.0)
    tilted = {**FRAME, "e1": [np.cos(a), 0.0, -np.sin(a)], "n": [np.sin(a), 0.0, np.cos(a)]}
    t = np.array(rf.external_wrench(ld, tilted)["components"])
    assert np.isclose(np.linalg.norm(t[:3]), np.linalg.norm(out["components"][:3])) and not np.isclose(t[0], out["components"][0])
    with pytest.raises(ValueError, match="complete"):
        rf.external_wrench({"pin_force_n": [0.0, -80.0, 0.0], "rpm": 1751.0}, FRAME)        # a reaction is not an external load


@pytest.mark.parametrize("fold", (1, -1))
def test_seating_follows_the_fold_direction(fold):
    w = [0.0, 80.0, 0.0, 0.0, 0.0, -fold * 250.0]
    assert rf.seating_moment(w, fold) == 250.0 and rf.seating_moment(w, -fold) == -250.0


def test_an_omitted_or_reversed_component_fails_the_check_and_is_named():
    intended = np.array([4.5, 85.9, -6.3, 248.0, -5.7, -258.0])
    assert rf.compare(intended, intended, **SCALES)["ok"]
    for k, name in ((2, "Fz"), (4, "My"), (5, "Mz")):
        wrong = intended.copy()
        wrong[k] = 0.0
        c = rf.compare(intended, wrong, **SCALES)
        assert not c["ok"] and c["failed"] == [name]
    flipped = intended.copy()
    flipped[2] *= -1.0
    assert rf.compare(intended, flipped, **SCALES)["failed"] == ["Fz"]
    # a near-zero component is judged by the absolute tolerance, not by a ratio to itself
    small = np.array([0.0, 85.9, 0.0, 0.0, 0.004, 0.0])
    assert rf.compare(small, np.array([0.0, 85.9, 0.0, 0.0, 0.0, 0.0]), **SCALES)["ok"]


def test_the_earlier_single_tab_force_does_not_carry_the_intended_resultant():
    intended = np.array([4.5, 85.9, -6.3, 248.0, -5.7, -258.0])
    lever, fold = 56.6, 1
    tab = rf.single_tab_wrench(pin_force_n=85.9, seating_moment_nmm=258.0, chord_couple_nmm=248.0, lever_mm=lever, fold=fold)
    c = rf.compare(intended, tab, **SCALES)
    assert not c["ok"] and {"Fz", "My"} <= set(c["failed"])                   # the force along the pin has the couple's sign, and no span couple
    assert np.isclose(tab[3], 248.0) and np.isclose(tab[5], -258.0)            # what it does carry: the two couples it was built from


def case(**kw):
    base = dict(candidate="X", joint_sha256="a" * 64, specimen_sha256="b" * 64, purpose="rotor_equivalent", wrench=[4.5, 85.9, -6.3, 248.0, -5.7, -258.0],
                origin_mm=[0.0, 0.0, 0.0], retention="head_and_clip", pin={"material": "steel", "diameter_mm": 8.0}, source="test")
    return rf.load_case(**{**base, **kw})


def test_case_identity_changes_with_the_load_the_purpose_the_pin_and_the_retention():
    a = case()
    assert a["kind"] == rf.CASE_KIND and len(a["sha256"]) == 64 and a["sha256"] == case()["sha256"]
    for change in (dict(wrench=[4.5, 85.9, 6.3, 248.0, -5.7, -258.0]), dict(purpose="fixture"), dict(retention="single_node"),
                   dict(pin={"material": "pla", "diameter_mm": 7.7}), dict(specimen_sha256="c" * 64)):
        assert case(**change)["sha256"] != a["sha256"]
    with pytest.raises(ValueError, match="six"):
        case(wrench=[0.0, 85.9, 0.0])
    with pytest.raises(ValueError, match="purpose"):
        case(purpose="rotor")


def run(case_, label="base", converged=True, **kw):
    r = {"model": rf.MODEL_KIND, "label": label, "case_sha256": case_["sha256"], "converged": converged,
         "checks": {"intended_vs_applied": {"ok": True}, "intended_vs_reacted": {"ok": True}},
         "demand": {"in_plane_tension": {"mpa": 13.2, "zone": "tail_root"}, "across_layer_tension": {"mpa": 6.5, "zone": "stop_wall"}},
         "retention": {"class": "head_and_clip_contact"}}
    r.update(kw)
    return r


def test_an_archived_single_tab_run_or_another_case_is_not_accepted_as_a_current_run():
    c = case()
    ok = rf.usable(run(c), c)
    assert ok["usable"] and ok["reasons"] == []
    old = {"label": "combined", "converged": True, "load": {"force_n": [4.5, 85.9, 4.4]}}          # model 2 record: no model kind, no case
    assert rf.usable(old, c)["reasons"] == ["not a run of contact model 3 (an earlier, single-tab model)"]
    other = rf.usable(run(case(wrench=[0.0, 85.9, 0.0, 0.0, 0.0, 0.0])), c)
    assert not other["usable"] and "another load case" in other["reasons"][0]
    failed = rf.usable(run(c, converged=False, error="MapdlExitedError"), c)
    assert not failed["usable"] and "did not converge" in failed["reasons"][0]
    bad = rf.usable(run(c, checks={"intended_vs_applied": {"ok": False, "failed": ["Fz"]}, "intended_vs_reacted": {"ok": True}}), c)
    assert not bad["usable"] and "Fz" in bad["reasons"][0]


def test_utilisation_is_reported_with_and_without_the_safety_factor_for_the_criteria_that_have_an_allowable():
    u = rf.utilisation(run(case())["demand"], {"in_plane_mpa": 40.0, "interlayer_mpa": 20.0}, safety_factor=2.0)
    assert u["governing"]["criterion"] == "in_plane_tension"
    assert np.isclose(u["governing"]["ratio_to_allowable"], 0.33) and np.isclose(u["governing"]["utilisation_with_safety_factor"], 0.66)
    assert u["safety_factor"] == 2.0 and set(u["criteria"]) == {"in_plane_tension", "across_layer_tension"}
    assert "interlayer_shear" in u["not_assessed"] and "across_layer_compression" in u["not_assessed"]


def test_a_mesh_verdict_needs_three_levels_and_a_last_step_that_is_small_and_not_growing():
    crit = rf.MESH_CRITERION
    assert rf.mesh_verdict([13.2, 13.4], [0.6, 0.5])["verdict"] == "insufficient levels"
    grow = rf.mesh_verdict([13.2, 13.4, 16.5], [0.6, 0.5, 0.4])
    assert grow["verdict"] == "not converged" and np.isclose(grow["last_step_percent"], 23.13, atol=0.05)
    assert rf.mesh_verdict([12.0, 12.9, 13.1], [0.6, 0.5, 0.4])["verdict"] == "converged"            # 7.5 %, then 1.6 %
    assert rf.mesh_verdict([10.0, 10.02, 10.05], [0.6, 0.5, 0.4])["verdict"] == "converged"         # both steps inside the noise band
    creeping = rf.mesh_verdict([13.0, 12.9, 12.63], [0.6, 0.5, 0.4])                    # under 5 % but each step larger than the last
    assert creeping["verdict"] == "not converged" and "growing" in creeping["why"]
    assert rf.mesh_verdict([10.0, None, 10.2], [0.4, 0.2, 0.1])["verdict"] == "insufficient levels"   # a failed level is not skipped over
    assert rf.mesh_verdict([10.0, 10.1, float("nan")], [0.4, 0.2, 0.1])["verdict"] == "insufficient levels"   # nor is a NaN a level
    assert crit["levels"] == 3 and crit["last_step_percent"] == 5.0
    # a value below the allowable is not a reason to call it converged
    assert rf.mesh_verdict([1.0, 2.0, 4.0], [0.4, 0.2, 0.1])["verdict"] == "not converged"


def test_pin_section_resultants_follow_from_the_forces_on_the_pin():
    # a pin in double shear: 86 N from the tongue at z = 0, 43 N back from each cheek at z = +-2.2, nothing along the axis
    on_pin = {"tongue": {"z_mm": 0.0, "wrench": rf.wrench([0.0, 86.0, 0.0])},
              "cheek_pos": {"z_mm": 2.2, "wrench": rf.wrench([0.0, -43.0, 0.0], at=[0.0, 0.0, 2.2])},
              "cheek_neg": {"z_mm": -2.2, "wrench": rf.wrench([0.0, -43.0, 0.0], at=[0.0, 0.0, -2.2])}}
    s = rf.pin_sections(on_pin, planes_mm=[1.25, -1.25], diameter_mm=8.0)
    assert np.isclose(s["free_body_residual_n"], 0.0, atol=1e-9)
    top = s["sections"][0]
    assert np.isclose(top["shear_n"], 43.0) and np.isclose(top["axial_n"], 0.0)
    assert np.isclose(top["bending_nmm"], 43.0 * (2.2 - 1.25))
    area = np.pi * 16.0
    assert np.isclose(top["stress_mpa"]["shear_max"], 4.0 / 3.0 * 43.0 / area)
    assert np.isclose(top["stress_mpa"]["bending"], 32.0 * top["bending_nmm"] / (np.pi * 512.0))
    # the tongue drags the pin toward +z and the head, under the -z cheek, holds it back: tension in the shank between them,
    # which is a real axial stress on the pin's axis too
    on_pin["head"] = {"z_mm": -3.05, "wrench": rf.wrench([0.0, 0.0, -5.4], at=[0.0, 0.0, -3.05])}
    on_pin["tongue"]["wrench"] = rf.wrench([0.0, 86.0, 5.4])
    s = rf.pin_sections(on_pin, planes_mm=[1.25, -1.25], diameter_mm=8.0)
    assert np.isclose(s["sections"][1]["axial_n"], 5.4) and np.isclose(s["sections"][0]["axial_n"], 0.0)
    assert np.isclose(s["sections"][1]["stress_mpa"]["axial"], 5.4 / area)


def test_a_peak_at_a_point_support_gives_no_pin_verdict_in_either_direction():
    held = rf.retention_class({"springs": {"pin_nodes_at_mm": [[0.0, 0.0, -4.05]]}, "pin": {"diameter_mm": 7.7}})
    assert held["class"] == "single_node_axial_hold" and held["pin_verdict"] == "none"
    assert "not evidence" in held["why"]
    real = rf.retention_class(run(case()))
    assert real["class"] == "head_and_clip_contact" and real["pin_verdict"] == "by section resultants; local peaks unresolved"


# ---- the case builder of the contact tool (no mesher and no solver are imported at module level)
def tool():
    import importlib.util
    import sys
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "reports/prototype_13in_20261118/rotor_loads_20261203/tools/fe_rotor.py"
    spec = importlib.util.spec_from_file_location("fe_rotor_tool", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("fe_rotor_tool", mod)
    spec.loader.exec_module(mod)
    return mod


GEO = {"candidate": "X", "kit_sha256": "a" * 64, "specimen_sha256": "b" * 64, "pin_diameter_mm": 8.0, "printed_pin_diameters_mm": [7.7, 7.8, 7.9]}
EXT = [1.852, 85.39, 6.326, 247.658, 5.696, -257.548]
RC = {"reference_point": "own speed", "specimen_sha256": "b" * 64,
      "load_points": {"own speed": {"rpm": 1751.0, "wrench": {"components": EXT}}, "allowance": {"rpm": 2097.0, "wrench": {"components": [2.6, 122.5, 9.6, 388.8, 11.4, -366.4]}}},
      "retention": {"axial_gap_mm": 0.15, "axial_gap_max_mm": 0.35}, "refine_groups": {"root": ["tail_root_low", "tail_root_high"]},
      "refine_sizes_mm": [0.3, 0.15, 0.075], "fixture": {"wrench": [4.548, 85.856, 4.374, 247.658, 0.0, -257.548], "note": "one force at the tab"}}


def test_every_run_of_the_tool_names_its_case_and_a_mesh_or_friction_change_is_not_a_new_load_case():
    fe = tool()
    specs = {s["label"]: s for s in fe.cases(GEO, RC)}
    assert len(specs) == len(fe.cases(GEO, RC))                                  # labels are unique
    ident = {k: fe.case_of(GEO, RC, s) for k, s in specs.items()}
    base = ident["rotor"]
    assert base["purpose"] == "rotor_equivalent" and base["wrench"] == EXT and base["origin_mm"] == [0.0, 0.0, 0.0]
    same = ("rotor_mu04", "rotor_mu005", "rotor_ortho", "rotor_h06", "rotor_root_300", "rotor_root_150", "rotor_root_75", "rotor_c400")
    assert all(ident[k]["sha256"] == base["sha256"] for k in same)               # the model changes, the load case does not
    other = ("rotor_hold_node", "rotor_gapmax", "rotor_pla770", "rotor_allowance", "fixture_tab")
    assert len({ident[k]["sha256"] for k in other} | {base["sha256"]}) == len(other) + 1
    assert ident["fixture_tab"]["purpose"] == "fixture" and specs["fixture_tab"]["coupling"] == "tab_hole"
    assert not rf.compare(EXT, ident["fixture_tab"]["wrench"], 85.6, 357.4)["ok"]   # the fixture loading is not the rotor's
    assert specs["rotor_hold_node"]["retention"] == "single_node" and specs["rotor"]["retention"] == "head_and_clip"
    assert specs["rotor_pla770"]["pin_mat"] == "pla" and specs["rotor_pla770"]["pin_d"] == 7.7
    assert specs["rotor_root_75"]["refine"] == {"tail_root_low": 0.075, "tail_root_high": 0.075} and specs["rotor_root_75"]["h"] == specs["rotor"]["h"]
    # a stored run of one case is refused for another: the single-node hold is not the retained pin
    stored = run(base)
    assert rf.usable(stored, base)["usable"] and not rf.usable(stored, ident["rotor_hold_node"])["usable"]
