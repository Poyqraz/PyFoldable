"""Reachable motion of a clevis joint with a named pin: fit, played poses, the fold path, the reach test."""
import json
import math
from pathlib import Path

import pytest

from pyfoldable.prototype import clevis, clevis_kit, clevis_motion as cm

ROOT = Path(__file__).resolve().parents[2]
CT4 = ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen/spec.json"


@pytest.fixture(scope="module")
def spec():
    return clevis.ClevisSpec(**json.loads(CT4.read_text(encoding="utf-8"))["clevis"])


@pytest.fixture(scope="module")
def stub(spec):
    pytest.importorskip("build123d")
    return clevis.build(clevis.reference_design(ROOT), spec, stub_mm=clevis.SPECIMEN_STUB_MM)


def test_pin_fit_is_the_named_pin_not_the_nominal_interface(spec):
    printed, metal = cm.pin_fit(spec, 4.8), cm.pin_fit(spec, 5.0)
    assert printed["radial_clearance_per_interface_mm"] == pytest.approx(0.2)     # 4.8 in 5.2: not the nominal 0.1
    assert printed["tongue_in_plane_float_mm"] == pytest.approx(0.4)              # two interfaces act together
    assert metal["radial_clearance_per_interface_mm"] == pytest.approx(0.1)
    assert metal["tongue_in_plane_float_mm"] == pytest.approx(spec.hole_clearance_mm)
    assert printed["rocking_bound_by_faces_deg"] < printed["tongue_tilt_on_pin_deg"]   # the faces bound the rocking, not the pin
    with pytest.raises(ValueError, match="boşluklu girmiyor"):
        cm.pin_fit(spec, spec.hole_diameter_mm)


def test_fold_angles_always_contain_both_ends():
    angles = cm.fold_angles(96.25)
    assert angles[0] == 0.0 and angles[-1] == 96.25                # a missing endpoint would pass a coarse grid unnoticed
    assert all(b > a for a, b in zip(angles, angles[1:]))
    assert max(b - a for a, b in zip(angles, angles[1:]) if a >= 96.25 - 6.0) <= 1.0 + 1e-9
    assert cm.fold_angles(0.0) == [0.0]
    played = cm.fold_angles(96.25, first_deg=cm.OPEN_OFFSET_DEG)        # played poses start just off the seated stop
    assert played[0] == cm.OPEN_OFFSET_DEG and played[-1] == 96.25 and 0.0 not in played


def test_played_poses_carry_this_pins_float_and_move_the_pin_by_half(stub):
    thin, thick = cm.played_poses(stub, 4.7), cm.played_poses(stub, 5.0)
    r = lambda p: math.hypot(*p["shift_uv_mm"])                    # noqa: E731
    assert r(thin["in-plane 000"]) == pytest.approx(cm.FRACTION * 0.5)
    assert r(thick["in-plane 000"]) == pytest.approx(cm.FRACTION * 0.2)
    assert thin["in-plane 090"]["pin_shift_uv_mm"] == pytest.approx((0.0, 0.5 * cm.FRACTION * 0.5), abs=1e-12)
    assert thin["in-plane 045, rx+1"]["tilt"] == thin["w+0 rx+1 ry+0"]["tilt"]    # combined with the face-bounded rocking
    assert thin["nominal"]["shift_uv_mm"] == (0.0, 0.0) and "radial +u" not in thin      # no fixed-pin nominal float left
    assert len(thin) == 1 + 26 + 8 * 3


def test_unresolved_pose_is_blocked_never_clear(stub, monkeypatch):
    monkeypatch.setattr(clevis, "contact", lambda *a, **k: None)   # the kernel resolves nothing
    out = cm.path(stub, {"nominal": cm.played_poses(stub, 4.8)["nominal"]}, [0.0, 10.0])
    assert out["poses"]["nominal"]["blocked_at_deg"] == [0.0, 10.0]
    assert out["poses"]["nominal"]["unresolved_at_deg"] == [0.0, 10.0]
    assert cm.played_travel(out)["min_deg"] is None                # nothing is claimed clear


def test_path_names_the_bodies_and_moves_the_pin_with_the_pose(stub):
    hw = clevis_kit.hardware_posed(stub)
    pin = (("pin", hw["pin"]),)
    poses = cm.played_poses(stub, 4.8)
    out = cm.path(stub, {"nominal": poses["nominal"]}, [0.0, 20.0], pin + (("clip", hw["clip"]),))
    assert out["names"] == ["inner", "pin", "clip"] and out["angles_deg"] == [0.0, 20.0]
    assert out["poses"]["nominal"]["blocked_at_deg"] == [] and cm.played_travel(out)["min_deg"] == 20.0
    # the outboard float with the pin moved by half is clear of the pin; with the pin left at the hole centre (what the
    # fixed-pin check did) the same pose overlaps it: 0.38 mm of float against 0.2 mm of radial clearance
    row = cm.path(stub, {"p": poses["in-plane 090"]}, [0.0], pin)["poses"]["p"]["rows"][0]
    fixed = cm.path(stub, {"p": {**poses["in-plane 090"], "pin_shift_uv_mm": (0.0, 0.0)}}, [0.0], pin)["poses"]["p"]["rows"][0]
    assert row[2] is not None and row[2] <= clevis.OVERLAP_MM3 and fixed[2] > clevis.OVERLAP_MM3


def test_open_stop_limits_the_outboard_float(stub):
    """Pulled outboard by the pin's float, the tail's stop flank turns into its wall: the seated blade cannot take
    that float without turning. The pose is named as limited by the stop, not passed as free play."""
    got = cm.reachable_fraction(stub, cm.played_poses(stub, 4.8)["in-plane 090"], 0.0, steps=3)
    assert 0.0 <= got["fraction"] < 1.0 and got["limited_by"] == "stop tail on its wall"


def test_reach_test_separates_far_bodies_from_near_ones(stub, monkeypatch):
    b3d = pytest.importorskip("build123d")
    P = stub["meta"]["frame"]["P"]
    far = b3d.Pos(P[0], P[1] - 150.0, P[2]) * b3d.Solid.make_sphere(5.0)
    near = b3d.Pos(P[0], P[1] + 20.0, P[2] + 12.0) * b3d.Solid.make_sphere(5.0)
    out = cm.rotor_reach(stub, (("far", far), ("near", near)), 4.8)
    assert out["bodies"]["far"]["out_of_reach"] and not out["bodies"]["near"]["out_of_reach"]
    assert out["within_reach"] == ["near"]                          # a body within reach is never called clear by this test
    assert out["reach_mm"] > clevis.SPECIMEN_STUB_MM[1] + 18.0 and out["play_allowance_mm"] > 0.4
    assert out["bodies"]["opposite outer blade (any fold angle of either)"]["out_of_reach"]      # pins 198 mm apart
    # a body the kernel cannot triangulate gets a reach from its bounding box: larger, so never less safe
    monkeypatch.setattr(cm, "_vertices", lambda shape, tol=0.1: (_ for _ in ()).throw(AttributeError("no triangulation")))
    boxed = cm.rotor_reach(stub, (("far", far), ("near", near)), 4.8)
    from dataclasses import replace
    three = {**stub, "design": replace(stub["design"], planform=replace(stub["design"].planform, blade_count=3))}
    with pytest.raises(ValueError, match="two-bladed rotor only"):                # the opposite pin point is a two-blade statement
        cm.rotor_reach(three, (("far", far),), 4.8)
    assert boxed["reach_mm"] >= out["reach_mm"] - 0.11 and "upper bound" in boxed["reach_from"] and boxed["within_reach"] == ["near"]


def test_loads_take_a_complete_aero_resultant_and_stay_in_equilibrium(stub):
    import numpy as np
    P = np.array(stub["meta"]["frame"]["P"])
    lumped = clevis.loads(stub, 6000.0, 1.5, 0.3, 120.0)
    F = np.array([0.3, 0.0, 1.5])
    M = np.cross(np.array([0.0, 120.0, P[2]]) - P, F)
    full = clevis.loads(stub, 6000.0, aero_force_n=F, aero_moment_nmm=M)
    for k in ("pin_force_inplane_n", "pin_axial_force_n", "pin_couple_nmm", "stop_force_n", "seating_moment_nmm"):
        assert full[k] == pytest.approx(lumped[k], rel=1e-12, abs=1e-12)        # the same load, stated as a resultant
    assert full["equilibrium_residual_force_n"] < 1e-9 and full["equilibrium_residual_moment_nmm"] < 1e-6
    assert "equilibrium_residual_force_n" not in lumped                          # issued records keep their shape
    twisted = clevis.loads(stub, 6000.0, aero_force_n=F, aero_moment_nmm=M + np.array([0.0, -40.0, 0.0]))
    assert twisted["pin_couple_about_span_nmm"] == pytest.approx(full["pin_couple_about_span_nmm"] + 40.0)   # torsion is carried, not dropped
    assert twisted["equilibrium_residual_moment_nmm"] < 1e-6
    with pytest.raises(ValueError, match="complete aerodynamic resultant"):
        clevis.loads(stub, 6000.0, 1.0, 0.0, 100.0, aero_force_n=F, aero_moment_nmm=M)


def test_sweep_uses_precomputed_poses_and_refuses_a_missing_one(spec, monkeypatch):
    """Poses solved elsewhere (in parallel) feed the same sweep logic; a planned pose that is absent is an error."""
    joint = {"spec": spec, "inner": object(), "outer": object(),
             "meta": {"design_travel_deg": 8.0, "stop_tail_psi_deg": 270.0}}
    truth = lambda a: [0.5 if a < 0 else (2.0 if a > 14.6 else 0.0)]           # noqa: E731  stop behind, contact past 14.6 deg
    solved = []
    monkeypatch.setattr(clevis, "volume", lambda s: 1000.0)
    monkeypatch.setattr(clevis, "outer_at", lambda j, a, shape=None: a)
    monkeypatch.setattr(clevis, "contact", lambda a, b, v=None: (solved.append(a), truth(a)[0])[1])
    monkeypatch.setattr(clevis, "_stop_contact", lambda j: (spec.lap_radius_mm + 0.5, 270.0 - spec.fold * spec.tail_half_angle_deg))
    plain = clevis.sweep(joint, step_deg=1.0)
    n_plain, angles = len(solved), clevis.sweep_angles(joint, 1.0)
    assert angles[:4] == [-3.0, -2.0, -1.0, 0.0] and angles[-1] == 20.0          # both ends of the range are planned poses
    solved.clear()
    fed = clevis.sweep(joint, step_deg=1.0, precomputed={a: truth(a) for a in angles})
    assert fed == plain and 14.5 <= fed["clear_to_deg"] <= 14.6 and fed["stop_engages"]
    assert 0 < len(solved) < n_plain and all(a not in angles for a in solved)      # only the refinement was solved here
    with pytest.raises(KeyError, match="missing pose is not a clear one"):
        clevis.sweep(joint, step_deg=1.0, precomputed={a: truth(a) for a in angles if a != 20.0})


def test_specimen_stub_lengths_set_its_cuts_and_fixture_positions_and_it_is_not_the_issued_kit(spec):
    """``specimen(stub_mm=...)`` as the candidate specimens use it (12 / 15 mm; the issued kits keep 12 / 14)."""
    pytest.importorskip("build123d")
    ref, stub = clevis.reference_design(ROOT), (12.0, 15.0)
    sp = clevis.specimen(ref, spec, stub_mm=stub)
    m, Rw = sp["meta"], spec.wall_radius_mm
    assert m["stub_mm"] == stub and stub != clevis.SPECIMEN_STUB_MM          # other fixtures: another specimen than the kit's
    assert m["tab_lever_mm"] == pytest.approx(Rw + stub[1] + 0.5 * clevis.TAB_MM[1])                         # where the load acts
    assert m["clamp_hole_to_pin_mm"] == pytest.approx(Rw + spec.root_length_mm + stub[0] + 0.5 * clevis.CLAMP_MM)
    back = m["location"].inverse()                                           # the two parts in the hinge frame
    inner, outer = (back * sp[k] for k in ("inner", "outer"))
    for part in (inner, outer):
        assert part.is_valid() and part.volume > 100.0
    assert inner.bounding_box().min.Y == pytest.approx(-(Rw + spec.root_length_mm + stub[0] + clevis.CLAMP_MM), abs=0.05)   # clamp block end
    assert outer.bounding_box().max.Y == pytest.approx(Rw + stub[1] + clevis.TAB_MM[1], abs=0.05)                           # load tab end
    assert outer.bounding_box().min.Y < -spec.lap_radius_mm and inner.bounding_box().max.Y < Rw + 1.0     # tail inboard; cheeks end at the lap
    assert clevis.identity(ref, spec) == json.loads(CT4.with_name("predictions.json").read_text(encoding="utf-8"))["joint_sha256"]   # the joint is CT4's
    # export orientation: both blended parts stand on the fold-side edge flat, on the bed, in the positive quadrant
    axes = clevis.print_layer_axes(spec)
    assert (axes["clevis"]["axis"], axes["tongue"]["axis"]) == (0, 0)
    for part in clevis.print_oriented(sp):
        bb = part.bounding_box()
        assert (bb.min.X, bb.min.Y, bb.min.Z) == pytest.approx((0.0, 0.0, 0.0), abs=1e-6)
        assert bb.size.X < bb.size.Z < bb.size.Y                             # knuckle thickness across, chord up, span along the bed


def test_a_joint_feature_the_kernel_loses_is_a_failure_not_a_part(stub, spec, monkeypatch):
    """The tongue's tab is cut to the blade section; an intersection that comes back empty must not leave a body
    without its tab and stop tail."""
    b3d = pytest.importorskip("build123d")
    box = b3d.Solid.make_box(10.0, 10.0, 2.0)
    inside = b3d.Pos(2.0, 2.0, 0.5) * b3d.Solid.make_box(4.0, 4.0, 1.0)
    assert clevis.volume(clevis._inside(inside, box, "feature")) == pytest.approx(16.0)
    away = b3d.Pos(50.0, 0.0, 0.0) * b3d.Solid.make_box(4.0, 4.0, 1.0)
    with pytest.raises(RuntimeError, match="feature: the kernel returned 0.0 of 16.0"):
        clevis._inside(away, box, "feature")
    # the first operand order fails silently (empty result): the other orders recover the piece
    real, calls = clevis._bool, []

    def flaky(op, a, *more):
        calls.append(op)
        return real("&", away, box) if (op == "&" and len(calls) == 1) else real(op, a, *more)
    monkeypatch.setattr(clevis, "_bool", flaky)
    assert clevis.volume(clevis._inside(inside, box, "feature")) == pytest.approx(16.0) and len(calls) >= 2
    monkeypatch.setattr(clevis, "_bool", real)
    # the issued joint keeps its tab: the built body has material around the pin inboard of the split
    assert stub["outer"].bounding_box().min.Y < stub["meta"]["frame"]["P"][1] - spec.tab_radius_mm + 0.5


def test_reach_play_allowance_covers_every_tilt_the_faces_allow(stub, spec):
    """The reach test's tilt is a bound from the faces, not one sampled pose: no admissible pose tilts further."""
    tilt = cm.max_tilt_rad(stub)
    played = max(math.radians(math.hypot(*p["tilt"])) for p in clevis.admissible_play(stub, fraction=1.0).values())
    assert tilt >= played and tilt >= math.radians(clevis.play(spec)["rocking_deg"])
    out = cm.rotor_reach(stub, (), 4.8)
    fit = cm.pin_fit(spec, 4.8)
    assert out["tilt_bound_deg"] == pytest.approx(math.degrees(tilt))
    assert out["play_allowance_mm"] == pytest.approx(fit["tongue_in_plane_float_mm"] + spec.axial_gap_mm + tilt * out["reach_mm"])


def test_a_tongue_without_its_stop_tail_is_refused(spec, monkeypatch):
    """The stop is the tail's function: a tongue that comes out of the cut with its tab but no tail is not a part."""
    b3d = pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    fr = clevis.frame(d, spec)
    loc = b3d.Plane(origin=tuple(fr["P"]), x_dir=tuple(fr["e1"]), z_dir=tuple(fr["n"])).location
    shell = clevis._bool("-", b3d.Pos(0.0, 0.0, -50.0) * b3d.Solid.make_cylinder(300.0, 100.0),
                         b3d.Pos(0.0, 0.0, -60.0) * b3d.Solid.make_cylinder(spec.lap_radius_mm + 0.05, 120.0))
    beyond = clevis._w(shell).Moved(loc.wrapped)                    # everything further from the pin axis than the lap radius
    real = clevis._inside

    def no_tail(a, b, what, at_least=0.5):
        piece = real(a, b, what, at_least)
        return clevis._bool("-", piece, beyond) if "stop tail" in what else piece
    monkeypatch.setattr(clevis, "_inside", no_tail)
    with pytest.raises(RuntimeError, match="the stop tail is missing"):
        clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)


# ------------------------------------------------------------------- the shortened joint of the played checks
TOOLS = ROOT / "reports/prototype_13in_20261118/real_profile_20261202/tools"
PLAY_STUB_MM = (12.0, 15.0)                     # ``tools/candidate.py`` STUB_MM: the short joint of the play stage
PRIVATE = ROOT / "outputs/private/source"
FORWARD = PRIVATE / "candidates/SB-h231-p8-t20-c18-fwd55-r73/candidate_full.json"


def _crop_is_the_stub(joint, spec, stub):
    """Flat cut ends where ``stub_mm`` puts them, the stop tail still beyond the lap radius, two valid bodies."""
    Rw = spec.wall_radius_mm
    r_in, r_out = spec.hinge_radius_mm - Rw - spec.root_length_mm - stub[0], spec.hinge_radius_mm + Rw + stub[1]
    assert joint["inner"].bounding_box().min.Y == pytest.approx(r_in, abs=0.01)          # the cuts are planes of constant radius
    assert joint["outer"].bounding_box().max.Y == pytest.approx(r_out, abs=0.01)
    tongue = joint["meta"]["location"].inverse() * joint["outer"]                         # in the hinge frame
    assert tongue.bounding_box().min.Y < -spec.lap_radius_mm - 0.5 * spec.tail_reach_mm
    assert joint["meta"]["stub_mm"] == stub and joint["inner"].is_valid() and joint["outer"].is_valid()


def test_play_stage_stub_is_the_one_these_tests_build():
    assert f"STUB_MM = {PLAY_STUB_MM!r}" in (TOOLS / "candidate.py").read_text(encoding="utf-8")


def test_a_tab_union_the_kernel_loses_is_rebuilt_on_the_outer_loft_or_is_a_failure(spec, monkeypatch):
    """The kernel's silent failures of the tab union, injected (an empty shape; a body 13 mm³ short): the stub is then
    built with the same tab and tail cut to the outer loft, and when that union is lost too there is no body."""
    b3d = pytest.importorskip("build123d")
    ref = clevis.reference_design(ROOT)
    plain = clevis.build(ref, spec, stub_mm=PLAY_STUB_MM)
    assert plain["meta"]["tab_cut_to"] == "inner loft"             # the issued construction, where the kernel completes it
    _crop_is_the_stub(plain, spec, PLAY_STUB_MM)
    real, far = clevis._bool, b3d.Pos(500.0, 0.0, 0.0) * b3d.Solid.make_box(1.0, 1.0, 1.0)
    P = plain["meta"]["frame"]["P"]
    shave = b3d.Pos(P[0] - 1.5, P[1] - 4.5, P[2] - 1.5) * b3d.Solid.make_box(3.0, 3.0, 3.0)     # a bite out of the tab

    def lossy(lost):
        """``_bool`` whose unions number ``lost`` (the tab's first union is the second "+" of a build) come back wrong."""
        seen = []

        def run(op, a, *more):
            seen.append(op)
            n = seen.count("+")
            if op == "+" and n in lost:
                return real("&", a, far) if lost[n] == "empty" else real("-", real(op, a, *more), shave)
            return real(op, a, *more)
        return run
    for how in ("empty", "short"):
        monkeypatch.setattr(clevis, "_bool", lossy({2: how}))
        again = clevis.build(ref, spec, stub_mm=PLAY_STUB_MM)
        assert again["meta"]["tab_cut_to"] == "outer loft"
        _crop_is_the_stub(again, spec, PLAY_STUB_MM)
        # the same body, tab and tail included: nothing was dropped to make it build
        assert clevis.volume(again["outer"]) == pytest.approx(clevis.volume(plain["outer"]), abs=0.05)
        assert again["meta"]["tongue_neck_mm2"] == pytest.approx(plain["meta"]["tongue_neck_mm2"], abs=0.01)
    monkeypatch.setattr(clevis, "_bool", lossy({2: "empty", 3: "short"}))
    with pytest.raises(clevis.KernelFailure, match="tongue \\(outer\\): the union came back as"):
        clevis.build(ref, spec, stub_mm=PLAY_STUB_MM)


def test_stub_of_a_joint_whose_tab_reaches_the_blade_skin_keeps_its_whole_tongue(spec):
    """Public reproduction of the forward candidate's failure class: the NACA2412 template parent of family B with the
    issued interface and the pin at 55 % chord. The tab then reaches the section's skin, and on the kernel this was
    found with, the union of the tab with the outer body came back empty for the 12 / 15.25 mm stub (the build failed:
    "expected one solid, got 0") and 13.5 mm³ short for the 12 / 14.5 mm stub (the build passed). Whatever the kernel
    does, the two stubs must be the same body up to the shorter one's cut."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import rotor_family as rf
    dims = next(g for g in rf.search_grid("B", None) if abs(g.hinge_radius_mm / g.tip_radius_mm - 0.70) < 1e-9)
    d, s = rf.parent_design(ROOT, dims), clevis.with_spec(rf.joint_spec(spec, dims, "interface"), pin_x_mm=21.3)
    short, long_ = (12.0, 14.5), (12.0, 15.25)
    a, b = clevis.build(d, s, stub_mm=short), clevis.build(d, s, stub_mm=long_)
    for joint, stub in ((a, short), (b, long_)):
        _crop_is_the_stub(joint, s, stub)
        assert joint["meta"]["tab_cut_to"] in ("inner loft", "outer loft")
    cut = b3d.Pos(-200.0, 0.0, -200.0) * b3d.Solid.make_box(400.0, a["outer"].bounding_box().max.Y, 400.0)
    assert clevis.volume(clevis._bool("&", b["outer"], cut)) == pytest.approx(clevis.volume(a["outer"]), abs=1.0)


@pytest.mark.skipif(not (FORWARD.is_file() and (PRIVATE / "designs/src-R330.2-print.json").is_file()),
                    reason="the private source-derived blade (outputs/private, git-ignored) is absent: the forward candidate's own "
                           "12 / 15 mm stub, the geometry on which the tab union was first lost, cannot be built here")
def test_forward_candidate_stub_of_the_play_stage_builds_with_its_tab_and_tail():
    pytest.importorskip("build123d")
    from dataclasses import fields
    from pyfoldable.prototype.design import from_json
    rec = json.loads(FORWARD.read_text(encoding="utf-8"))
    d = from_json((PRIVATE / "designs/src-R330.2-print.json").read_text(encoding="utf-8"))
    names = {f.name for f in fields(clevis.ClevisSpec)}     # the record also holds derived values; a later field keeps its default
    s = clevis.ClevisSpec(**{k: v for k, v in rec["spec"].items() if k in names})
    assert clevis.identity(d, s) == rec["identity"]["joint_sha256"] and s.fold == 1      # the recorded candidate, forward fold
    stub = clevis.build(d, s, stub_mm=PLAY_STUB_MM)          # was: RuntimeError "tongue (outer): expected one solid, got 0"
    _crop_is_the_stub(stub, s, PLAY_STUB_MM)
    assert stub["meta"]["tab_cut_to"] in ("inner loft", "outer loft")
    # the candidate's stored specimen stands on other stub lengths, which the kernel completed: its joint is built as it was
    kept = tuple(rec["specimen"]["stub_mm"])
    assert kept != PLAY_STUB_MM and clevis.build(d, s, stub_mm=kept)["meta"]["tab_cut_to"] == "inner loft"


# ------------------------------------------------------------------- combined play through the fold
def test_combined_poses_join_each_face_state_with_the_named_pins_float(stub):
    combos, base = cm.combined_poses(stub, 4.7), cm.played_poses(stub, 4.7)
    assert len(combos) == 9 * 9 and set(cm.FACE_STATES) <= set(combos)
    assert combos["in-plane 045"] == base["in-plane 045"] and combos["in-plane 045, rx+1"] == base["in-plane 045, rx+1"]   # the names that existed
    both = combos["in-plane 090, w+1 rx+1 ry+1"]             # a combination the earlier pose set did not hold
    assert (both["tilt"], both["shift_w_mm"]) == (base["w+1 rx+1 ry+1"]["tilt"], base["w+1 rx+1 ry+1"]["shift_w_mm"])
    assert both["shift_uv_mm"] == base["in-plane 090"]["shift_uv_mm"] and both["pin_shift_uv_mm"] == pytest.approx((0.0, 0.5 * cm.FRACTION * 0.5), abs=1e-12)
    kept = cm.in_plane_scaled(both, 0.5)                     # the float is scaled, the pin with it; the faces' part is kept
    assert kept["tilt"] == both["tilt"] and kept["shift_uv_mm"][1] == pytest.approx(0.5 * both["shift_uv_mm"][1])
    assert kept["pin_shift_uv_mm"][1] == pytest.approx(0.5 * kept["shift_uv_mm"][1])


def test_contact_reading_separates_the_stop_from_binding_from_penetration_elsewhere(stub, spec):
    read = lambda kind, deg, play=0.4: cm.contact_class(stub, kind, deg, play)      # noqa: E731
    assert read(cm.STOP_CONTACT, 0.0) == read(cm.STOP_CONTACT, cm.OPEN_OFFSET_DEG) == "stop contact"
    seat = math.degrees(math.asin(0.4 / spec.lap_radius_mm))                  # a floated blade seats turned by up to this
    assert read(cm.STOP_CONTACT, seat) == "stop contact" and read(cm.STOP_CONTACT, 0.3, 0.0) == "binding inside the joint"
    assert read(cm.STOP_CONTACT, 30.0) == "binding inside the joint"          # the same place in mid-fold is not the stop
    for kind in cm.JOINT_CONTACTS:
        assert read(kind, 0.0) == "binding inside the joint"
    assert read("blade bodies outside the joint", 80.0) == read("hub", 80.0) == "penetration elsewhere"
    assert read(None, 10.0) == read("inner body (place unresolved)", 10.0) == "unresolved"
    names = {cm.classify(stub, "inner", (r, psi, w)) for r in (1.0, 10.0, 18.0, 19.0, 30.0) for psi in (0.0, 258.0) for w in (0.0, 1.3, 2.0)}
    assert names <= {cm.STOP_CONTACT, "blade bodies outside the joint", *cm.JOINT_CONTACTS} and len(names) >= 5   # every name is read


def _states(monkeypatch, rule):
    """``follow`` on scripted states: rule(float magnitude, fold angle) -> None (clear) or (contact, reading)."""
    solved = []

    def fake(joint, pose, fold_deg, hardware=(), volumes=None):
        mag = math.hypot(*pose["shift_uv_mm"])
        solved.append((round(mag, 6), fold_deg))
        hit = rule(mag, fold_deg)
        if hit is None:
            return {"fold_deg": fold_deg, "overlap_mm3": [0.0, 0.0], "clear": True}
        # a third item scripts the second body (the pin): its overlap, or None for a kernel failure there
        return {"fold_deg": fold_deg, "overlap_mm3": [None if hit[1] == "unresolved" else 0.5, hit[2] if len(hit) > 2 else 0.0], "clear": False,
                "body": "inner", "contact": hit[0], "reading": hit[1], "at_radius_psi_w": None}
    monkeypatch.setattr(cm, "state", fake)
    return solved


def test_follow_takes_the_clear_part_of_the_float_through_the_fold_and_stops_at_the_first_blocked_state(stub, monkeypatch):
    pose = {"tilt": (0.1, 0.0), "shift_w_mm": 0.05, "shift_uv_mm": (0.0, 0.4), "pin_shift_uv_mm": (0.0, 0.2)}
    angles = [0.25, 15.0, 30.0, 84.0, 85.0, 86.0]
    stop, rim = (cm.STOP_CONTACT, "stop contact"), ("tongue rim or tail on the slot wall", "binding inside the joint")
    # seated and just off the stop the tail takes half of the float; at 85 deg the tongue's rim meets the slot wall
    solved = _states(monkeypatch, lambda m, a: stop if (a <= 0.25 and m > 0.21) else rim if a >= 85.0 else None)
    out = cm.follow(stub, pose, angles, contact_deg=86.25)
    assert out["seated_open"]["reading"] == "stop contact" and out["start_limit"]["contact"] == cm.STOP_CONTACT
    assert out["in_plane_fraction"] == pytest.approx(0.5) and out["pose_followed"]["shift_uv_mm"] == pytest.approx((0.0, 0.2))
    assert out["pose_followed"]["tilt"] == pose["tilt"] and out["pose_followed"]["pin_shift_uv_mm"] == pytest.approx((0.0, 0.1))
    assert out["followed_from_deg"] == 0.25 and out["clear_to_deg"] == 84.0 and [r[0] for r in out["rows"]] == [0.25, 15.0, 30.0, 84.0, 85.0]
    assert out["first_blocked"]["fold_deg"] == 85.0 and out["first_blocked"]["reading"] == "binding inside the joint"
    assert out["first_blocked"]["blocked_without_float"] and out["float_left"] == []      # blocked whatever the float: no reduction helps
    assert not any(a > 85.0 for _, a in solved)                    # states past the first blocked one are not solved
    # a wall that leaves less float from 30 deg on takes the float down to what is clear there; the fold goes on with it
    # to the nominal fold's own contact pose, which is read as the end of the fold and not as binding
    end = ("outer blade's shoulder on a cheek rim", "binding inside the joint")
    _states(monkeypatch, lambda m, a: end if a > 86.0 else rim if (a >= 30.0 and m > 0.26) else None)
    less = cm.follow(stub, pose, angles, contact_deg=86.25)
    assert less["in_plane_fraction"] == 1.0 and less["in_plane_fraction_end"] == pytest.approx(0.625)
    assert less["float_left"] == [[30.0, pytest.approx(0.625), rim[0], rim[1]]] and less["pose_followed"]["shift_uv_mm"][1] == pytest.approx(0.25)
    assert less["clear_to_deg"] == 86.0 and less["first_blocked"]["fold_deg"] == 86.25 and less["first_blocked"]["reading"] == cm.NOMINAL_END
    assert less["first_blocked"]["contact"] == end[0] and [r[0] for r in less["rows"]] == angles + [86.25]
    # a wall that closes further at every angle: the float is reduced as often as allowed, then the pose counts as blocked
    _states(monkeypatch, lambda m, a: rim if m > (0.39 if a < 15.0 else 0.35 if a < 30.0 else 0.30 if a < 84.0 else 0.20) else None)
    used = cm.follow(stub, pose, angles, contact_deg=None, max_reductions=2)
    assert [r[0] for r in used["float_left"]] == [15.0, 30.0] and used["clear_to_deg"] == 30.0 and used["first_blocked"]["fold_deg"] == 84.0
    assert "not followed further" in used["first_blocked"]["note"] and used["in_plane_fraction"] > used["in_plane_fraction_end"] > 0.5
    # a float the seated stop does not allow at all is followed from the next angle, where the blade is off its stop
    _states(monkeypatch, lambda m, a: stop if (a <= 0.25 and m > 0.0) else None)
    late = cm.follow(stub, pose, angles, contact_deg=86.25)
    assert late["followed_from_deg"] == 15.0 and late["in_plane_fraction"] == 1.0 and late["start_limit"]["reading"] == "stop contact"
    assert late["rows"][-1][0] == 86.25 and late["clear_to_deg"] == 86.25 and late["first_blocked"] is None    # the contact pose is solved too
    # a pose without float has nothing to scale: blocked where it starts, it has no clear state
    _states(monkeypatch, lambda m, a: rim)
    faces = cm.follow(stub, {**pose, "shift_uv_mm": (0.0, 0.0), "pin_shift_uv_mm": (0.0, 0.0)}, angles)
    assert faces["clear_to_deg"] is None and faces["followed_from_deg"] is None and faces["first_blocked"]["fold_deg"] == 0.25
    assert faces["in_plane_fraction"] is None and faces["rows"] == []


def test_an_unresolved_state_ends_a_followed_pose_and_is_listed_never_counted_clear(stub, monkeypatch):
    pose = {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": (0.3, 0.0), "pin_shift_uv_mm": (0.15, 0.0)}
    angles = [0.25, 15.0, 30.0]
    _states(monkeypatch, lambda m, a: ("inner (overlap unresolved)", "unresolved") if a == 15.0 else None)
    out = cm.follow(stub, pose, angles, contact_deg=30.25)
    assert out["clear_to_deg"] == 0.25 and out["unresolved_at_deg"] == [15.0] and out["first_blocked"]["reading"] == "unresolved"
    ok = {**out, "clear_to_deg": 30.0, "first_blocked": None, "unresolved_at_deg": [], "rows": [[a, 0.0, 0.0] for a in angles]}
    summary = cm.combined_travel({"in-plane 000": out, "nominal": ok}, angles, 30.25)
    assert summary["min_deg"] == 0.25 and summary["limiting_pose"] == "in-plane 000" and summary["limiting_contact"]["reading"] == "unresolved"
    assert summary["unresolved"] == {"in-plane 000": [15.0]} and summary["blocked_before_nominal_contact"] == ["in-plane 000"]
    assert summary["poses"] == 2 and summary["angles_deg"] == angles and summary["states_solved"] == (2 + 1) + (3 + 1)
    assert summary["first_blocked_states"] == {"unresolved: inner (overlap unresolved)": 1, "clear": 1} and "sampled" in summary["resolution"]
    # unresolved with the whole float and clear with less: the pose goes on with less, and the angle stays listed as unresolved
    _states(monkeypatch, lambda m, a: ("inner (overlap unresolved)", "unresolved") if (a == 15.0 and m > 0.2) else None)
    on = cm.follow(stub, pose, angles, contact_deg=None)
    assert on["clear_to_deg"] == 30.0 and on["unresolved_at_deg"] == [15.0] and on["float_left"][0][0::3] == [15.0, "unresolved"]
    assert cm.combined_travel({"p": on}, angles)["unresolved"] == {"p": [15.0]} and on["in_plane_fraction_end"] < 0.7
    # the real state: a kernel that resolves nothing gives an unresolved, blocked state
    monkeypatch.undo()
    monkeypatch.setattr(clevis, "contact", lambda *a, **k: None)
    st = cm.state(stub, pose, 10.0, (("pin", cm.pin_shank(stub, 4.7)),))
    assert not st["clear"] and st["overlap_mm3"] == [None, None] and st["reading"] == "unresolved" and "unresolved" in st["contact"]
    monkeypatch.setattr(clevis, "contact", lambda *a, **k: (_ for _ in ()).throw(ValueError("the kernel threw")))
    thrown = cm.state(stub, pose, 10.0)                            # an exception from the kernel is unresolved too, not a crash and not clear
    assert not thrown["clear"] and thrown["overlap_mm3"] == [None] and thrown["reading"] == "unresolved"


def test_seated_outboard_float_is_the_stop_and_the_rest_of_it_folds_with_the_pin_moved(stub):
    """On the solids (CT4 stub, loosest printed pin): rocked and floated outboard, the seated blade meets its stop; the
    part of the float the stop leaves is clear just off it and at 20 deg, with the pin's shank moved by half of it."""
    pose = cm.combined_poses(stub, 4.7)["in-plane 090, rx+1"]
    out = cm.follow(stub, pose, [cm.OPEN_OFFSET_DEG, 20.0], (("pin", cm.pin_shank(stub, 4.7)),), steps=2)
    assert not out["seated_open"]["clear"] and out["seated_open"]["contact"] == cm.STOP_CONTACT and out["seated_open"]["reading"] == "stop contact"
    assert 0.0 < out["in_plane_fraction"] <= 1.0 and out["clear_to_deg"] == 20.0 and out["first_blocked"] is None
    assert len(out["rows"][0]) == 3 and all(v is not None and v <= clevis.OVERLAP_MM3 for r in out["rows"] for v in r[1:])   # inner, pin


def test_the_pin_turns_with_the_folded_pose(stub):
    """A pose's float is applied before the fold, so at 60 deg the tongue hole's offset has turned by 60 deg and the
    pin sits at half of that. Left at half of the open pose's offset it would lie 0.33 mm off the hole's centre and
    overlap the tongue (radial clearance 0.2 mm): a binding that is not there."""
    pose = cm.played_poses(stub, 4.8)["in-plane 090"]
    pin, f = cm.pin_shank(stub, 4.8), stub["spec"].fold
    turned = cm.state(stub, pose, 60.0, (("pin", pin),))
    assert turned["overlap_mm3"][1] is not None and turned["overlap_mm3"][1] <= clevis.OVERLAP_MM3
    o = clevis.outer_at(stub, f * 60.0, clevis.outer_played(stub, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"]))
    left = cm._moved(stub, pin, pose["pin_shift_uv_mm"])
    assert clevis.contact(left, o, clevis.volume(pin)) > clevis.OVERLAP_MM3
    row = cm.path(stub, {"p": pose}, [60.0], (("pin", pin),))["poses"]["p"]["rows"][0]      # ``path`` moves it the same way
    assert row[2] is not None and row[2] <= clevis.OVERLAP_MM3


# ------------------------------------------------------------------- each sampled state on its own
def _base(out):
    return {s["fold_deg"]: s for s in out["states"] if not s.get("refinement")}


def test_account_reads_each_angle_on_its_own_and_names_what_limits_it(stub, monkeypatch):
    pose = {"tilt": (0.1, 0.0), "shift_w_mm": 0.05, "shift_uv_mm": (0.0, 0.4), "pin_shift_uv_mm": (0.0, 0.2)}
    angles = [0.0, 0.25, 15.0, 30.0]
    stop, rim = (cm.STOP_CONTACT, "stop contact"), ("tongue rim or tail on the slot wall", "binding inside the joint")
    # the seated stop takes half of the float at the open pose and just off it; in the fold the whole pose is clear again
    # (``follow`` would have carried the half to the end and said nothing about the whole pose there)
    _states(monkeypatch, lambda m, a: rim if a > 30.0 else stop if (a <= 0.25 and m > 0.21) else None)
    seat = cm.account(stub, pose, angles, contact_deg=30.25)
    got = _base(seat)
    assert [got[a]["class"] for a in (0.0, 0.25, 15.0, 30.0, 30.25)] == [cm.SEATING, cm.SEATING, cm.CLEAR, cm.CLEAR, cm.FOLD_END]
    assert got[0.25]["in_plane_fraction"] == pytest.approx(0.5) and got[0.25]["without_float"] == "clear" and got[0.25]["contact"] == cm.STOP_CONTACT
    assert got[15.0]["in_plane_fraction"] == 1.0 and got[30.25]["in_plane_fraction"] is None      # no float is bisected at the fold's own end
    first, last = seat["changes"]
    assert (first["from"], first["to"], first["sampled_deg"]) == (cm.SEATING, cm.CLEAR, [0.25, 15.0])
    assert first["between_deg"][0] == 0.25 and 0.0 < first["between_deg"][1] - 0.25 <= 0.25           # 14.75 deg halved six times
    assert sum(1 for s in seat["states"] if s.get("refinement")) == 6 and last["between_deg"] == [30.0, 30.25]
    assert seat["unresolved"] == [] and seat["angles_deg"] == angles + [30.25]
    assert [s["fold_deg"] for s in seat["states"]] == sorted(s["fold_deg"] for s in seat["states"])
    # a wall that takes part of the float in mid-fold: contact-constrained there, the whole pose clear on both sides of it
    _states(monkeypatch, lambda m, a: rim if (a == 15.0 and m > 0.26) else None)
    slide = cm.account(stub, pose, angles, contact_deg=30.25)
    got = _base(slide)
    assert [got[a]["class"] for a in (0.0, 0.25, 15.0, 30.0, 30.25)] == [cm.CLEAR, cm.CLEAR, cm.CONSTRAINED, cm.CLEAR, cm.CLEAR]
    assert got[15.0]["in_plane_fraction"] == pytest.approx(0.625) and got[15.0]["reading"] == "binding inside the joint"
    assert [c["between_deg"][1] - c["between_deg"][0] <= 0.25 for c in slide["changes"]] == [True, True] and slide["changes"][0]["between_deg"][1] == 15.0
    # blocked whatever the float: binding, from where it starts; a pose without float has none to give up
    _states(monkeypatch, lambda m, a: rim if a >= 15.0 else None)
    bound = _base(cm.account(stub, pose, angles, contact_deg=30.25))
    assert [bound[a]["class"] for a in (0.25, 15.0, 30.0, 30.25)] == [cm.CLEAR, cm.BINDING, cm.BINDING, cm.FOLD_END]
    assert bound[15.0]["without_float"] == "binding inside the joint" and bound[15.0]["in_plane_fraction"] is None
    faces = _base(cm.account(stub, {**pose, "shift_uv_mm": (0.0, 0.0), "pin_shift_uv_mm": (0.0, 0.0)}, angles))
    assert faces[15.0]["class"] == cm.BINDING and faces[0.25]["in_plane_fraction"] is None and 30.25 not in faces
    # seated on the stop without its float (a rocked tongue's sliver there) and pushed onto another face with it: the float is
    # what the joint takes up, on top of the intended seating; giving it up leads back to the stop, so this is not binding
    _states(monkeypatch, lambda m, a: None if a > 0.0 else rim if m > 0.0 else stop)
    on_stop = _base(cm.account(stub, pose, angles))[0.0]
    assert on_stop["class"] == cm.CONSTRAINED and on_stop["without_float"] == "stop contact" and on_stop["in_plane_fraction"] is None


def test_a_stop_contact_does_not_hide_another_body_that_overlaps_or_is_unresolved(stub, monkeypatch):
    pose = {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": (0.4, 0.0), "pin_shift_uv_mm": (0.2, 0.0)}
    angles = [0.0, 0.25, 15.0]
    stop = (cm.STOP_CONTACT, "stop contact")
    # on the stop and, in the same state, the pin overlapping: that is not the intended seating, and giving up the float does not clear it
    _states(monkeypatch, lambda m, a: (*stop, 0.3) if a <= 0.25 else None)
    both = cm.account(stub, pose, angles)
    assert [_base(both)[a]["class"] for a in angles] == [cm.BINDING, cm.BINDING, cm.CLEAR]
    assert cm.account_summary({"p": both})["passable_with_reduced_float_to_deg"] is None        # not passable from the first angle on
    # on the stop and the pin's overlap unresolved: unresolved, and listed
    _states(monkeypatch, lambda m, a: (*stop, None) if a <= 0.25 else None)
    blind = cm.account(stub, pose, angles)
    assert [_base(blind)[a]["class"] for a in angles] == [cm.UNRESOLVED, cm.UNRESOLVED, cm.CLEAR]
    assert {(u["fold_deg"], u["stage"]) for u in blind["unresolved"]} >= {(0.0, "whole pose"), (0.25, "whole pose")}
    # the stop alone is still the intended seating
    _states(monkeypatch, lambda m, a: stop if a <= 0.25 else None)
    assert [_base(cm.account(stub, pose, angles))[a]["class"] for a in angles] == [cm.SEATING, cm.SEATING, cm.CLEAR]


def test_account_keeps_every_unresolved_state_and_its_summary_never_calls_a_blocked_end_clear(stub, monkeypatch):
    pose = {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": (0.4, 0.0), "pin_shift_uv_mm": (0.2, 0.0)}
    angles = [0.0, 0.25, 15.0, 30.0]
    rim, lost = ("tongue rim or tail on the slot wall", "binding inside the joint"), ("inner (overlap unresolved)", "unresolved")
    # the kernel fails inside the bisection of a float a wall has taken: the smaller float found clear stands, the failures stay listed
    _states(monkeypatch, lambda m, a: None if a != 15.0 else rim if m > 0.26 else lost if m > 0.16 else None)
    part = cm.account(stub, pose, angles, contact_deg=30.25)
    assert _base(part)[15.0]["class"] == cm.CONSTRAINED and _base(part)[15.0]["in_plane_fraction"] == pytest.approx(0.375)
    assert [(u["fold_deg"], u["in_plane_fraction"], u["stage"]) for u in part["unresolved"]] == [(15.0, 0.5, "float bisection"), (15.0, 0.4375, "float bisection")]
    # the whole pose unresolved: never clear and never "reduced float", whatever fraction is clear beside it
    _states(monkeypatch, lambda m, a: lost if (a == 15.0 and m > 0.31) else None)
    whole = cm.account(stub, pose, angles, contact_deg=30.25)
    at = _base(whole)[15.0]
    assert at["class"] == cm.UNRESOLVED and at["in_plane_fraction"] == pytest.approx(0.75) and whole["unresolved"][0]["stage"] == "whole pose"
    assert whole["unresolved"][0]["in_plane_fraction"] == 1.0 and len(whole["unresolved"]) == 3
    # the state without float unresolved: sliding cannot be told from binding, so it is unresolved
    _states(monkeypatch, lambda m, a: None if a != 15.0 else rim if m > 0.0 else lost)
    blind = cm.account(stub, pose, angles)
    assert _base(blind)[15.0]["class"] == cm.UNRESOLVED and blind["unresolved"][0]["stage"] == "without float"
    # ---- the summary: three separate statements
    _states(monkeypatch, lambda m, a: rim if a > 30.0 else (cm.STOP_CONTACT, "stop contact") if (a <= 0.25 and m > 0.21) else None)
    seat = cm.account(stub, pose, angles, contact_deg=30.25)
    good = cm.account_summary({"seat": seat, "part": part})
    assert good["whole_pose_set_clear_deg"] == [30.0, 30.0]             # at 15 deg one pose holds part of its float only
    assert good["passable_with_reduced_float_to_deg"] == 30.0 and good["first_not_passable"]["classes"] == {cm.FOLD_END: 1, cm.CLEAR: 1}
    assert good["first_not_passable"]["fold_deg"] == 30.25 and good["binding"] == []
    assert [(u["pose"], u["fold_deg"], u["stage"]) for u in good["unresolved"]] == [("part", 15.0, "float bisection")] * 2
    assert {(r["pose"], r["fold_deg"], r["class"]) for r in good["reduced"] if not r["refinement"]} == {
        ("seat", 0.0, cm.SEATING), ("seat", 0.25, cm.SEATING), ("part", 15.0, cm.CONSTRAINED)}
    assert good["by_angle"][2] == {"fold_deg": 15.0, "classes": {cm.CLEAR: 1, cm.CONSTRAINED: 1}} and good["poses"] == 2
    bad = cm.account_summary({"seat": seat, "whole": whole})
    assert bad["passable_with_reduced_float_to_deg"] == 0.25 and bad["first_not_passable"] == {"fold_deg": 15.0, "classes": {cm.CLEAR: 1, cm.UNRESOLVED: 1}}
    assert bad["whole_pose_set_clear_deg"] is None and bad["unresolved"][0]["pose"] == "whole"    # 30 deg lies past an unresolved state
    assert bad["states_solved"] == seat["states_solved"] + whole["states_solved"]
