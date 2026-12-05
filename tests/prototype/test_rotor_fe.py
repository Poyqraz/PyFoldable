"""Load transfer, case identity and summary rules of the rotor-equivalent contact model (no solver, no CAD)."""
import copy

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


def checked(intended, actual=None, tolerance=None, second=(10.0, -20.0, 5.0)):
    """A load check as the contact tool stores it: about the origin and about a second point."""
    actual = intended if actual is None else actual
    at = lambda w: rf.about(w, [0.0, 0.0, 0.0], second)                       # noqa: E731
    w = np.asarray(intended, dtype=float)                                     # the scales the tool uses: the load's own force and moment
    scales = {"force_scale_n": float(np.linalg.norm(w[:3])), "moment_scale_nmm": max(float(np.linalg.norm(w[3:])), 1.0)}
    c = rf.compare(intended, actual, **scales, tolerance=tolerance)
    c["second_point"] = rf.compare(at(intended), at(actual), **scales, tolerance=tolerance)
    c["ok"], c["failed"] = bool(c["ok"] and c["second_point"]["ok"]), sorted(set(c["failed"]) | set(c["second_point"]["failed"]))
    return c


def run(case_, label="base", converged=True, **kw):
    """A complete stored run of contact model 3: every check of the contract, the support shares, the free bodies."""
    w = np.array(case_["wrench"])
    r = {"model": rf.MODEL_KIND, "label": label, "case_sha256": case_["sha256"], "converged": converged, "solver_converged": [True, True, True, True],
         "checks": {"intended_vs_applied": checked(w), "applied_vs_reacted": checked(w, w + [0.0, 0.0, 0.0, 0.3, -0.2, 0.1], rf.EQUILIBRIUM_TOLERANCE),
                    "contact_force_sign": {"ok": True, "failed": []}},
         "equilibrium": {"spring_force_ratio": 0.0013, "spring_moment_ratio": 0.0048},
         "free_body": {"tongue_residual_ratio": 0.0008, "pin_residual_ratio": 0.0001},
         "demand": {"in_plane_tension": {"mpa": 13.2, "zone": "tail_root"}, "across_layer_tension": {"mpa": 6.5, "zone": "stop_wall"}},
         "retention": {"class": "head_and_clip_contact"}}
    r.update(kw)
    return r


def without(d, *path):
    """A deep copy of a record with one field removed."""
    d = copy.deepcopy(d)
    x = d
    for k in path[:-1]:
        x = x[k]
    del x[path[-1]]
    return d


def having(d, value, *path):
    """A deep copy of a record with one field set."""
    d = copy.deepcopy(d)
    x = d
    for k in path[:-1]:
        x = x[k]
    x[path[-1]] = value
    return d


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
    wrong = np.array(c["wrench"])
    wrong[2] = 0.0
    bad = rf.usable(having(run(c), checked(np.array(c["wrench"]), wrong), "checks", "intended_vs_applied"), c)
    assert not bad["usable"] and "Fz" in bad["reasons"][0]


def test_a_run_is_refused_when_a_check_of_the_contract_is_missing_or_empty():
    c = case()
    full = run(c)
    assert rf.usable(full, c)["usable"]
    for name in rf.REQUIRED_CHECKS + ("contact_force_sign",):
        got = rf.usable(without(full, "checks", name), c)
        assert not got["usable"] and any(name.replace("_", " ") in x and "missing" in x for x in got["reasons"]), (name, got)
    # a bare flag is not a check: the numbers it stands for must be in the record
    flag_only = rf.usable(having(full, {"intended_vs_applied": {"ok": True}}, "checks"), c)
    assert not flag_only["usable"] and any("six" in x for x in flag_only["reasons"])
    assert not rf.usable(without(full, "checks", "applied_vs_reacted", "second_point"), c)["usable"]       # both points, not one
    assert not rf.usable(without(full, "checks"), c)["usable"]
    for path in (("equilibrium",), ("free_body",), ("solver_converged",), ("equilibrium", "spring_moment_ratio"), ("free_body", "pin_residual_ratio")):
        got = rf.usable(without(full, *path), c)
        assert not got["usable"] and got["reasons"], path


def test_stored_numbers_are_checked_again_and_a_flag_that_contradicts_them_is_refused():
    c = case()
    full = run(c)
    w = np.array(c["wrench"])
    # the flag says ok, the numbers are 30 N.mm apart
    off = checked(w, w + [0.0, 0.0, 0.0, 30.0, 0.0, 0.0], rf.EQUILIBRIUM_TOLERANCE)
    off["ok"], off["failed"] = True, []
    off["second_point"]["ok"], off["second_point"]["failed"] = True, []
    got = rf.usable(having(full, off, "checks", "applied_vs_reacted"), c)
    assert not got["usable"] and any("Mx" in x and "contradict" in x for x in got["reasons"])
    # a looser tolerance than the declared one is not this model's check
    loose = checked(w, w + [0.0, 0.0, 0.0, 30.0, 0.0, 0.0], {"relative": 0.2, "abs_force_n": 0.05, "abs_moment_nmm": 1.0})
    assert loose["ok"] and not rf.usable(having(full, loose, "checks", "applied_vs_reacted"), c)["usable"]
    # a check of some other load is not this case's check
    other = np.array([0.0, 85.9, 0.0, 0.0, 0.0, 0.0])
    got = rf.usable(having(full, checked(other), "checks", "intended_vs_applied"), c)
    assert not got["usable"] and any("not this case" in x for x in got["reasons"])
    # malformed: a NaN, five components, a string
    for bad in (float("nan"), None):
        broken = having(full, [1.0, 2.0, 3.0, 4.0, 5.0, bad], "checks", "applied_vs_reacted", "actual")
        assert not rf.usable(broken, c)["usable"]
    assert not rf.usable(having(full, [1.0] * 5, "checks", "intended_vs_applied", "second_point", "intended"), c)["usable"]
    assert not rf.usable(having(full, "ok", "checks", "intended_vs_applied"), c)["usable"]
    # supports and free bodies are numbers with limits, and the summary flag cannot overrule them
    assert any("support" in x for x in rf.usable(having(full, 0.05, "equilibrium", "spring_force_ratio"), c)["reasons"])
    assert any("free body" in x for x in rf.usable(having(full, 0.05, "free_body", "tongue_residual_ratio"), c)["reasons"])
    assert any("load step 2" in x for x in rf.usable(having(full, [True, False, True, True], "solver_converged"), c)["reasons"])
    assert not rf.usable(having(full, float("nan"), "equilibrium", "spring_force_ratio"), c)["usable"]
    # a check judged against a load scale larger than the case's own is no check: any error would pass it
    big = checked(w, w + [0.0, 0.0, 0.0, 30.0, 0.0, 0.0], rf.EQUILIBRIUM_TOLERANCE)
    for part in (big, big["second_point"]):
        part.update(ok=True, failed=[], moment_scale_nmm=1.0e6)
    got = rf.usable(having(full, big, "checks", "applied_vs_reacted"), c)
    assert not got["usable"] and any("load scale" in x for x in got["reasons"])
    assert any("load scale" in x for x in rf.usable(having(full, 1.0e6, "checks", "intended_vs_applied", "force_scale_n"), c)["reasons"])
    # the second point is the model's own: a check about some other point, or one whose second-point load is not the first's, is refused
    moved = checked(w, second=(0.0, 0.0, 0.0))
    assert any("second point" in x for x in rf.usable(having(full, moved, "checks", "intended_vs_applied"), c)["reasons"])
    assert any("second point" in x for x in rf.usable(having(full, [9.0] * 6, "checks", "applied_vs_reacted", "second_point", "intended"), c)["reasons"])
    # and what was applied carries the case's force (its moment differs by the load point's travel, which is not a fault)
    other_force = checked(w + [0.0, 20.0, 0.0, 0.0, 0.0, 0.0], tolerance=rf.EQUILIBRIUM_TOLERANCE)
    assert any("not this case" in x for x in rf.usable(having(full, other_force, "checks", "applied_vs_reacted"), c)["reasons"])
    # and the other way round: everything checks, but the record itself says the run failed
    assert any("record says" in x for x in rf.usable(having(full, False, "converged"), c)["reasons"])


PHYS = dict(case_sha256="c" * 64, specimen_sha256="b" * 64, geometry={"record_sha256": "d" * 64, "step_sha256": {"clevis": "1" * 64, "tongue": "2" * 64}},
            pin={"material": "steel", "diameter_mm": 8.0, "hole_diameter_mm": 8.2},
            retention={"head": {"diameter_mm": 12.0, "height_mm": 1.6}, "clip": {"outer_diameter_mm": 12.0, "thickness_mm": 1.0}, "axial_gap_mm": 0.15,
                       "head_gap_mm": 0.05, "pin_end_mm": 1.2, "interface": "integral ring"},
            friction=0.2, material={"model": "isotropic", "print_axes": {"clevis": 0, "tongue": 0, "pin": 2}},
            load_application={"coupling": "stub_slab", "coupling_nodes": 60, "load_at": "cg", "at_mm": [-2.44, 27.55, -0.22], "link": "spider"},
            boundary={"clamp_from_v_mm": -59.7})


def test_the_physical_case_changes_with_hardware_load_following_and_geometry_and_the_mesh_does_not_change_it():
    a = rf.physical_case(**PHYS)
    assert a["kind"] == rf.PHYSICAL_KIND and a["sha256"] == rf.physical_case(**PHYS)["sha256"] and a["implementation"] == rf.MODEL_REVISION
    changes = (("retention", "head", "diameter_mm", 14.0), ("retention", "clip", "thickness_mm", 0.7), ("retention", "axial_gap_mm", 0.35),
               ("retention", "interface", "separate clip in a groove"), ("load_application", "at_mm", [-2.44, 29.55, -0.22]),
               ("load_application", "link", "rbe3"), ("load_application", "load_at", "centroid"), ("geometry", "step_sha256", {"clevis": "9" * 64, "tongue": "2" * 64}),
               ("friction", 0.4), ("material", "model", "orthotropic"), ("boundary", "clamp_from_v_mm", -73.7), ("pin", "material", "pla"))
    seen = {a["sha256"]}
    for *path, value in changes:
        seen.add(rf.physical_case(**having(PHYS, value, *path))["sha256"])
    assert len(seen) == len(changes) + 1                                        # every change is another physical case
    assert rf.physical_case(**having(PHYS, None, "retention"))["sha256"] not in seen       # and so is a pin held at a node
    # mesh levels of one physical case: the same case, different meshes
    m = [rf.mesh_identity(a["sha256"], h_contact_mm=0.9, refine=ref, h_far_mm=2.0) for ref in ({}, {"hole": 0.6}, {"hole": 0.4})]
    assert len({x["sha256"] for x in m}) == 3 and {x["physical_sha256"] for x in m} == {a["sha256"]}
    assert rf.mesh_identity(a["sha256"], h_contact_mm=0.9, refine={"hole": 0.6}, h_far_mm=2.0)["sha256"] == m[1]["sha256"]


def test_a_run_of_another_head_or_load_point_is_refused_although_the_six_components_match():
    c = case()
    mine = {**PHYS, "case_sha256": c["sha256"]}
    phys = rf.physical_case(**mine)
    stored = run(c, physical_sha256=phys["sha256"])
    assert rf.usable(stored, c, phys) == {"usable": True, "reasons": [], "identity": "stored physical-case identity"}
    for *path, value in (("retention", "head", "diameter_mm", 14.0), ("load_application", "at_mm", [-2.44, 29.55, -0.22]), ("retention", "axial_gap_mm", 0.35)):
        got = rf.usable(stored, c, rf.physical_case(**having(mine, value, *path)))
        assert not got["usable"] and "another physical case" in got["reasons"][0]
    # a run that predates the stored identity: compared field by field with what it recorded, and said to be so
    legacy = run(c, pin={"material": "steel", "diameter_mm": 8.0}, friction=0.2, material_model="isotropic",
                 retention={"class": "head_and_clip_contact", "hardware": {"head": {"diameter_mm": 12.0, "height_mm": 1.6},
                                                                         "clip": {"outer_diameter_mm": 12.0, "thickness_mm": 1.0},
                                                                         "axial_gap_mm": 0.15, "head_gap_mm": 0.05, "pin_end_mm": 1.2}},
                 load={"load_at_mm": [-2.44, 27.55, -0.22], "coupling": "stub_slab", "coupling_nodes": 60, "link": "beam spider (BEAM188)"})
    got = rf.usable(legacy, c, phys)
    assert got["usable"] and got["identity"].startswith("recorded fields only")
    assert not rf.usable(legacy, c, phys, strict=True)["usable"]                # a new configuration's conclusions need the stored identity
    got = rf.usable(legacy, c, rf.physical_case(**having(mine, 14.0, "retention", "head", "diameter_mm")))
    assert not got["usable"] and any("head" in x and "12" in x and "14" in x for x in got["reasons"])
    assert any("load point" in x for x in rf.usable(legacy, c, rf.physical_case(**having(mine, [-2.44, 29.55, -0.22], "load_application", "at_mm")))["reasons"])
    assert any("coupling" in x for x in rf.usable(legacy, c, rf.physical_case(**having(mine, "rbe3", "load_application", "link")))["reasons"])
    # a legacy run that recorded none of it cannot be matched to any hardware
    assert not rf.usable(run(c), c, phys)["usable"]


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


def test_a_mesh_verdict_needs_real_refinement_levels_of_one_physical_case():
    vals = [9.38, 9.53, 9.58]
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17])["verdict"] == "converged"
    for sizes, word in (([0.5, 0.5, 0.5], "distinct"), ([0.17, 0.31, 0.56], "distinct"), ([0.56, 0.31, 0.30], "distinct"), ([0.56, 0.31], "number"),
                        ([0.56, 0.31, 0.0], "positive"), ([0.56, float("nan"), 0.17], "positive"), ([0.56, None, 0.17], "positive"), ([0.56, -0.31, 0.17], "positive")):
        got = rf.mesh_verdict(vals, sizes)
        assert got["verdict"] == "not a refinement study" and word in got["why"], (sizes, got)
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], cases=["a", "a", "a"], meshes=["1", "2", "3"])["verdict"] == "converged"
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], cases=["a", "a", "b"])["verdict"] == "not a refinement study"       # another head, say
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], cases=["a", None, "a"])["verdict"] == "not a refinement study"
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], cases=["a", "a", "a"], meshes=["1", "2", "2"])["verdict"] == "not a refinement study"
    # levels solved with different solver settings are not one series either
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], solvers=[None, None, None])["verdict"] == "converged"
    assert rf.mesh_verdict(vals, [0.56, 0.31, 0.17], solvers=["{}", "{}", '{"unsym": 1}'])["verdict"] == "not a refinement study"
    # zero at every level is no change, and leaving zero is a change without a ratio
    assert rf.mesh_verdict([0.0, 0.0, 0.0], [0.56, 0.31, 0.17])["verdict"] == "converged"
    assert rf.mesh_verdict([0.0, 0.0, 2.0], [0.56, 0.31, 0.17])["verdict"] == "not converged"
    assert rf.MESH_CRITERION["last_step_percent"] == 5.0 and rf.MESH_CRITERION["noise_percent"] == 1.0           # the criterion itself is unchanged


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


GEO = {"candidate": "X", "kit_sha256": "a" * 64, "specimen_sha256": "b" * 64, "pin_diameter_mm": 8.0, "printed_pin_diameters_mm": [7.7, 7.8, 7.9],
       "hole_diameter_mm": 8.2, "clamp_from_v_mm": -59.7, "print": {"clevis": {"axis": 0}, "tongue": {"axis": 0}, "pin": {"axis": 2}}}
EXT = [1.852, 85.39, 6.326, 247.658, 5.696, -257.548]
RC = {"reference_point": "own speed", "specimen_sha256": "b" * 64,
      "load_points": {"own speed": {"rpm": 1751.0, "wrench": {"components": EXT}}, "allowance": {"rpm": 2097.0, "wrench": {"components": [2.6, 122.5, 9.6, 388.8, 11.4, -366.4]}}},
      "retention": {"axial_gap_mm": 0.15, "axial_gap_max_mm": 0.35, "head": {"diameter_mm": 12.0, "height_mm": 1.0},
                    "clip": {"outer_diameter_mm": 12.0, "thickness_mm": 1.0}, "pin_end_mm": 1.2, "hardware": "S5", "seat_radius_mm": 6.5, "seat_land": True},
      "load_application": {"at_mm": [-2.44, 27.55, -0.22]},
      "refine_groups": {"root": ["tail_root_low", "tail_root_high"], "contact": ["cheek_hole_neg", "cheek_hole_pos", "tongue_hole", "pin_body"]},
      "refine_sizes_mm": [0.3, 0.15, 0.075], "refine_sizes_by_group": {"contact": [0.6, 0.4]},
      "fixture": {"wrench": [4.548, 85.856, 4.374, 247.658, 0.0, -257.548], "note": "one force at the tab"}}
STEPS = {"clevis": "1" * 64, "tongue": "2" * 64}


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


def test_the_tool_gives_mesh_levels_one_physical_case_and_a_changed_head_load_point_or_solid_another():
    fe = tool()
    specs = {s["label"]: s for s in fe.cases(GEO, RC)}
    phys = {k: fe.physical_of(GEO, RC, s, STEPS) for k, s in specs.items()}
    mesh = {k: fe.mesh_of(phys[k], s, RC) for k, s in specs.items()}
    levels = ("rotor", "rotor_contact_600", "rotor_contact_400", "rotor_root_300", "rotor_h06")
    assert {"rotor_contact_600", "rotor_contact_400"} <= set(specs) and "rotor_contact_300" not in specs       # the group's own sizes
    assert specs["rotor_contact_400"]["refine"] == {k: 0.4 for k in RC["refine_groups"]["contact"]}
    assert len({phys[k]["sha256"] for k in levels}) == 1 and len({mesh[k]["sha256"] for k in levels}) == len(levels)
    base = phys["rotor"]
    # friction, the largest axial play, the load at the coupling and a pin held at a node are other physical cases
    others = ("rotor_mu04", "rotor_gapmax", "rotor_at_coupling", "rotor_hold_node", "rotor_ortho", "rotor_pla770", "rotor_c400")
    assert len({phys[k]["sha256"] for k in others} | {base["sha256"]}) == len(others) + 1
    assert fe.case_of(GEO, RC, specs["rotor_at_coupling"])["sha256"] == fe.case_of(GEO, RC, specs["rotor"])["sha256"]      # with the same six components
    # the same spec against a case file with another head, another load point, or other solids
    for changed in (having(RC, 14.0, "retention", "head", "diameter_mm"), having(RC, [-2.44, 29.55, -0.22], "load_application", "at_mm"),
                    having(RC, "H12", "retention", "hardware")):
        assert fe.case_of(GEO, changed, specs["rotor"])["sha256"] == fe.case_of(GEO, RC, specs["rotor"])["sha256"]
        other = fe.physical_of(GEO, changed, specs["rotor"], STEPS)
        assert other["sha256"] != base["sha256"]
        assert not rf.usable(run(fe.case_of(GEO, RC, specs["rotor"]), physical_sha256=base["sha256"]), fe.case_of(GEO, changed, specs["rotor"]), other)["usable"]
    assert fe.physical_of(GEO, RC, specs["rotor"], {**STEPS, "clevis": "9" * 64})["sha256"] != base["sha256"]
    assert fe.physical_of(GEO, RC, {**specs["rotor"], "link": "spider"}, STEPS)["sha256"] != base["sha256"]
    assert fe.physical_of(GEO, RC, specs["rotor"], None)["sha256"] != base["sha256"]            # a record read without its solids is not the run's case
    # a solver setting (how often the contact stiffness is updated, more increments) is the run's, not the physical case's
    tuned = {**specs["rotor"], "contact_update": 2, "ls2_substeps": 20}
    assert fe.physical_of(GEO, RC, tuned, STEPS)["sha256"] == base["sha256"]
    assert fe.mesh_of(base, tuned, RC)["sha256"] != mesh["rotor"]["sha256"] and fe.mesh_of(base, tuned, RC)["mesh"]["solver"] == {"contact_update": 2, "ls2_substeps": 20}
    assert "solver" not in mesh["rotor"]["mesh"]                                                 # and a run without one keeps the identity it had
    # the regions a local size is put on are part of the mesh: the same sizes on other regions are another mesh
    wider = {**RC, "probes": [{"name": n, "body": "clevis", "radius_mm": 9.0} for n in RC["refine_groups"]["contact"]]}
    lvl = specs["rotor_contact_400"]
    assert fe.mesh_of(fe.physical_of(GEO, wider, lvl, STEPS), lvl, wider)["sha256"] != fe.mesh_of(phys["rotor_contact_400"], lvl, RC)["sha256"]
    assert fe.physical_of(GEO, wider, lvl, STEPS)["sha256"] == phys["rotor_contact_400"]["sha256"]


# ---- which regions a tensile verdict covers (the 2026-12-05 correction)
def _zone(in_plane, across, at=(1.0, 2.0, 0.5)):
    return {"s_in_plane_max": [in_plane, *at], "s_across_layers_max": [across, *at], "s1": [max(in_plane, across), *at]}


STRESS = {"tongue_hole": _zone(13.852, 8.9186), "tongue_hole_side": _zone(13.852, 2.4735), "tongue_part": _zone(13.852, 8.9186),
          "tail_root": _zone(9.67, 4.77), "cheek_hole_neg": _zone(11.037, 6.8489), "cheek_hole_pos": _zone(9.017, 2.062),
          "clevis_part": _zone(11.037, 6.8489), "stop_wall": _zone(7.32, 6.36), "tongue_coupling_region": _zone(18.39, 2.43),
          "pin": _zone(9.06, 5.77), "cheek_root_outer_fibre_pos": None}
ALLOW = {"in_plane_mpa": 40.0, "interlayer_mpa": 20.0}


def test_the_tongue_hole_peak_is_in_the_governing_set_and_no_below_limit_claim_survives_it():
    d = rf.demands({"stress": STRESS})
    assert d["assessed"] and d["criteria"]["across_layer_tension"]["mpa"] == pytest.approx(8.9186)
    assert d["criteria"]["across_layer_tension"]["zone"] in ("tongue_hole", "tongue_part") and d["criteria"]["across_layer_tension"]["contact_zone"]
    u = rf.utilisation(d["criteria"], ALLOW, safety_factor=2.0)
    assert u["governing"]["criterion"] == "across_layer_tension" and u["governing"]["utilisation_with_safety_factor"] == pytest.approx(0.89186)
    # the finest stored level of the seat revision: above one, and said to be an unresolved contact-edge peak, not a failure prediction
    fine = rf.demands({"stress": {**STRESS, "tongue_hole": _zone(13.935, 11.389), "tongue_part": _zone(13.935, 11.389)}})
    g = rf.utilisation(fine["criteria"], ALLOW, 2.0)["governing"]
    assert g["utilisation_with_safety_factor"] == pytest.approx(1.1389) and g["contact_zone"] is True
    # the coupling region and the steel pin are named as left out, with the reason, and their peaks stay visible
    assert set(d["excluded"]) == {"tongue_coupling_region", "pin"} and all(v["why"] and v["in_plane_mpa"] for v in d["excluded"].values())
    assert d["criteria"]["in_plane_tension"]["mpa"] == pytest.approx(13.852)             # not the coupling region's 18.39
    assert d["empty_zones"] == ["cheek_root_outer_fibre_pos"]


def test_a_zone_nobody_listed_is_counted_and_incomplete_data_is_never_a_pass():
    new = rf.demands({"stress": {**STRESS, "seat_land_edge_neg": _zone(5.0, 17.5)}})         # a region added by a later model
    assert new["criteria"]["across_layer_tension"]["zone"] == "seat_land_edge_neg" and new["criteria"]["across_layer_tension"]["mpa"] == 17.5
    for broken in ({"stress": {**STRESS, "tongue_hole": {"s_in_plane_max": [13.8, 0, 0, 0]}}},              # one criterion missing in a zone
                   {"stress": {**STRESS, "tongue_hole": _zone(float("nan"), 8.9)}}, {"stress": {**STRESS, "tongue_hole": "n/a"}},
                   {"stress": {}}, {"stress": {"pin": _zone(9.0, 5.0)}}, {}, {"stress": {k: None for k in STRESS}}):
        d = rf.demands(broken)
        assert d["assessed"] is False and d["why"] and "criteria" not in d
    with pytest.raises(ValueError, match="not assessed"):
        rf.utilisation(rf.demands({}).get("criteria"), ALLOW, 2.0)


def test_an_absent_core_zone_a_bad_place_and_a_printed_pin_are_not_passed_over():
    """Review of 2026-12-05: a record without the tongue-hole zone read as complete, and the pin was left out whatever it was made of."""
    for gone in ("tongue_hole", "tongue_part", "clevis_part"):
        d = rf.demands({"stress": {k: v for k, v in STRESS.items() if k != gone}})
        assert d["assessed"] is False and gone in d["why"]
    no_cheek = rf.demands({"stress": {k: v for k, v in STRESS.items() if not k.startswith("cheek_hole")}})
    assert no_cheek["assessed"] is False and "cheek_hole" in no_cheek["why"]
    assert rf.demands({"stress": {**STRESS, "cheek_hole_pos": None}})["assessed"] is True                     # one cheek zone with no nodes: the other one is there
    bad_place = {"stress": {**STRESS, "tongue_hole": {"s_in_plane_max": [13.8, None, 0, 0], "s_across_layers_max": [8.9, "x", 0, 0]}}}
    assert rf.demands(bad_place)["assessed"] is False                                                        # not a crash, and not a pass
    with pytest.raises(ValueError, match="not assessed"):
        rf.utilisation({"tau_interlayer": {"mpa": 1.0}}, ALLOW, 2.0)                                          # a demand with no tensile criterion
    steel = rf.demands({"stress": STRESS, "pin": {"material": "steel"}})
    assert "pin_across_layer_tension" not in steel["criteria"] and "steel" in steel["excluded"]["pin"]["why"]
    printed = rf.demands({"stress": {**STRESS, "pin": _zone(3.0, 16.6)}, "pin": {"material": "pla"}})
    assert printed["criteria"]["pin_across_layer_tension"]["mpa"] == 16.6 and "pin" not in printed["excluded"]
    g = rf.utilisation(printed["criteria"], ALLOW, 2.0)["governing"]
    assert g["criterion"] == "pin_across_layer_tension" and g["utilisation_with_safety_factor"] == pytest.approx(1.66)
