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
