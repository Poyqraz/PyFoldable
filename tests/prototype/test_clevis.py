"""Clevis/tongue joint: travel and seating laws, the solids, equilibrium, the specimen, the kit and its evidence."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pytest

from pyfoldable.prototype import clevis, clevis_kit, design as pd, fit

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "reports/prototype_13in_20261118/CT1_clevis_specimen"
STUDY = ROOT / "reports/prototype_13in_20261118/clevis_development_20261126"
REVIEW = ROOT / "reports/prototype_13in_20261118/joint_review_20261126"


@pytest.fixture(scope="module")
def ref():
    return clevis.reference_design(ROOT)


@pytest.fixture(scope="module")
def spec():
    return clevis.ClevisSpec()


@pytest.fixture(scope="module")
def specimen(ref, spec):
    pytest.importorskip("build123d")
    return clevis.specimen(ref, spec)


@pytest.fixture(scope="module")
def swept(specimen):
    return clevis.sweep(specimen, step_deg=6.0)


@pytest.fixture(scope="module")
def joint(ref, spec):
    pytest.importorskip("build123d")
    return clevis.build(ref, spec)                                   # the full blade: the loads are its loads


def test_travel_law_reproduces_the_engineers_solid_result_and_closes_below_the_edge_distance():
    # the engineer's file: 13.2 mm from the pin to the leading edge, slot wall at 16.3 mm
    eng = json.loads((REVIEW / "alternative_clevis.json").read_text(encoding="utf-8"))
    law = clevis.travel_law(13.2, 16.3)
    assert law == pytest.approx(71.9, abs=0.1) and abs(law - eng["fold"]["forward_clear_to_deg"]) < 1.0
    assert clevis.travel_law(13.2, 13.2) == 0.0 and clevis.travel_law(13.2, 10.0) == 0.0
    for travel in (72.0, 100.0, 140.0):
        assert clevis.travel_law(12.0, clevis.lap_radius_for(12.0, travel)) == pytest.approx(travel)
    assert clevis.lap_radius_for(12.0, 140.0) == pytest.approx(12.0 / math.sin(math.radians(20.0)))


def test_frame_puts_the_layers_in_the_chord_plane_and_keeps_the_centrifugal_force_off_the_pin_axis(ref, spec):
    fr = clevis.frame(ref, spec)
    chord, twist = ref.section(spec.hinge_radius_mm)
    assert fr["tilt_deg"] == pytest.approx(twist) and fr["chord_mm"] == pytest.approx(chord)
    e1, e2, n = fr["e1"], fr["e2"], fr["n"]
    assert abs(e1 @ n) < 1e-12 and abs(e2 @ n) < 1e-12 and np.allclose(np.cross(e1, e2), n)
    assert n @ np.array([0.0, 1.0, 0.0]) == 0.0                      # the span direction: no axial centrifugal load
    assert fr["to_le_mm"] + fr["to_te_mm"] == pytest.approx(chord, rel=0.02)
    shaft = clevis.frame(ref, clevis.with_spec(spec, axis="shaft"))
    assert shaft["tilt_deg"] == 0.0 and np.allclose(shaft["n"], [0.0, 0.0, 1.0])
    with pytest.raises(ValueError):
        clevis.frame(ref, clevis.with_spec(spec, pin_x_mm=40.0))


def test_centrifugal_moment_turns_the_blade_toward_the_side_of_its_centre_of_gravity():
    P, n = np.array([4.0, 99.0, 0.0]), np.array([0.0, 0.0, 1.0])
    m, om2 = 0.004, (6000.0 * clevis.RPM) ** 2
    for x_cg, sign in ((8.0, 1.0), (0.0, -1.0)):                    # trailing-edge side of the radial line, then leading
        S = m * np.array([x_cg, 125.0])
        cf = clevis.centrifugal_moment(S, 0.0, 0.0, P, n, 6000.0)
        assert cf["about_axis_nmm"] == pytest.approx(om2 * m * (99.0 * x_cg - 4.0 * 125.0) / 1000.0)
        assert math.copysign(1.0, cf["about_axis_nmm"]) == sign      # + is forward
        assert cf["axial_force_n"] == 0.0


def test_seating_follows_the_pin_position_and_the_fold_direction(ref, spec):
    fwd = {px: clevis.study_row(ref, clevis.with_spec(spec, pin_x_mm=px)) for px in (2.0, 3.5, 4.5, 6.0)}
    assert [fwd[px]["seated"] for px in (2.0, 3.5, 4.5, 6.0)] == [False, False, True, True]
    assert fwd[2.0]["cf_about_axis_nmm"] > fwd[3.5]["cf_about_axis_nmm"] > 0 > fwd[4.5]["cf_about_axis_nmm"]
    back = clevis.study_row(ref, clevis.with_spec(spec, fold=-1, pin_x_mm=3.0))
    assert back["seated"] and back["edge_distance_mm"] > fwd[4.5]["edge_distance_mm"] + 5.0   # the trailing edge is far
    assert back["travel_deg"] == 0.0 and "katlanma yok" in back["reason"]                        # R = 18.5 < 19.8
    assert "hedef 140" in fwd[4.5]["reason"] and "ayırıyor" in fwd[3.5]["reason"]


def test_spec_is_validated_and_the_identity_follows_the_joint(ref, spec):
    assert not clevis.validate(ref, spec)
    assert clevis.validate(ref, clevis.with_spec(spec, axis="tilted"))
    assert clevis.validate(ref, clevis.with_spec(spec, hinge_radius_mm=30.0))
    assert clevis.validate(ref, clevis.with_spec(spec, tab_radius_mm=3.0))
    with pytest.raises(ValueError, match="sekmesi"):                                 # beyond the clipped fold-side edge
        clevis.build(ref, clevis.with_spec(spec, tab_radius_mm=12.5))
    assert clevis.validate(ref, clevis.with_spec(spec, axial_gap_mm=-0.1))
    assert clevis.validate(ref, clevis.with_spec(spec, tail_reach_mm=0.2))             # shorter than the radial gap
    assert clevis.identity(ref, spec) != clevis.identity(ref, clevis.with_spec(spec, lap_radius_mm=18.0))
    assert clevis.identity(ref, spec) != ref.identity


def test_specimen_solids_fold_as_the_law_says_and_the_stop_blocks_the_other_direction(specimen, swept, spec):
    for key in ("inner", "outer"):
        assert len(specimen[key].solids()) == 1 and specimen[key].is_valid() and specimen[key].volume > 0
    assert swept["open_overlap_mm3"] < 1e-3 and not swept["failed_poses_deg"]
    assert swept["stop_engages"] and swept["stop_overlap_at_1deg_mm3"] > 1.0     # the tail on its wall, 1 deg backward
    law = swept["law_travel_deg"]
    assert law == pytest.approx(100.0, abs=0.5)
    assert law - 1.0 <= swept["clear_to_deg"] <= law + 10.0                          # the law is for straight edges
    assert swept["first_contact_deg"] > swept["clear_to_deg"]


def test_outer_blade_is_in_equilibrium_and_the_stop_force_follows_the_seating_moment(joint, specimen, spec):
    ld = clevis.loads(joint, 6000.0)
    fr = joint["meta"]["frame"]
    assert not clevis.loads(specimen, 6000.0)["seated"]              # the short stub has another centre of gravity
    assert ld["seated"] and ld["stop_force_n"] == pytest.approx(ld["seating_moment_nmm"] / ld["stop_lever_mm"])
    o = clevis.mass_properties(joint)["outer"]
    S = o.mass_g / 1000.0 * np.array(o.cg_mm)
    om2 = (6000.0 * clevis.RPM) ** 2
    F_cf = om2 / 1000.0 * np.array([S[0], S[1], 0.0])
    F_stop = spec.fold * ld["stop_force_n"] * fr["e1"]
    assert np.allclose(F_cf + F_stop + np.array(ld["pin_force_n"]), 0.0, atol=1e-9)
    tail = -ld["stop_lever_mm"] * fr["e2"]
    assert (ld["moment_about_axis_nmm"] + np.cross(tail, F_stop) @ fr["n"]) == pytest.approx(0.0, abs=1e-6)
    assert abs(ld["pin_axial_force_n"]) < 0.05 * ld["cf_force_n"]
    # drag pushes the blade backward: on a forward-folding joint it adds to the seating
    wet = clevis.loads(joint, 6000.0, drag_n=0.5, aero_radius_mm=120.0)
    assert wet["seating_moment_nmm"] > ld["seating_moment_nmm"]
    with pytest.raises(ValueError):
        clevis.loads(joint, 6000.0, thrust_n=1.0)


def test_screening_rows_scale_with_speed_squared_and_cover_the_double_shear_path(joint):
    specimen = joint
    a, b = (clevis.strength(specimen, clevis.loads(specimen, r)) for r in (3000.0, 6000.0))
    assert {r["key"] for r in a} >= {"pin_shear", "pin_bending", "bearing_tongue", "bearing_cheeks", "net_tongue", "neck_tongue",
                                     "cheek_root", "stop_face", "stop_tail_bending", "stop_tail_root"}
    for ra, rb in zip(a, b):
        assert rb["stress_mpa"] == pytest.approx(4 * ra["stress_mpa"]) and rb["rpm_screening"] == pytest.approx(ra["rpm_screening"])
    ld = clevis.loads(specimen, 6000.0)
    P, C, s = ld["pin_force_inplane_n"], ld["pin_couple_nmm"], specimen["spec"]
    arm = s.tongue_mm + 2 * s.axial_gap_mm + s.cheek_mm
    assert next(r for r in b if r["key"] == "pin_shear")["stress_mpa"] == pytest.approx((P / 2 + C / arm) / (math.pi * s.pin_diameter_mm ** 2 / 4))
    # bearing is on the pin, not on the larger hole
    assert next(r for r in b if r["key"] == "bearing_tongue")["stress_mpa"] == pytest.approx(P / (s.pin_diameter_mm * s.tongue_mm))


def test_specimen_prints_on_flat_faces_and_its_fixtures_stay_off_the_knuckle(specimen, spec):
    inner, outer = clevis.print_oriented(specimen)
    for part in (inner, outer):
        bb = part.bounding_box()
        assert bb.min.Z == pytest.approx(0.0, abs=1e-6) and bb.min.X == pytest.approx(0.0, abs=1e-6)
    assert outer.bounding_box().size.Z == pytest.approx(clevis.TAB_MM[2], abs=0.05)     # flat: the tab is the tallest
    assert inner.bounding_box().size.X < spec.thickness_mm + 2.0                        # on edge: the knuckle is the width
    m = specimen["meta"]
    assert m["tab_lever_mm"] > spec.wall_radius_mm + 10.0
    assert m["clamp_hole_to_pin_mm"] > spec.wall_radius_mm + spec.root_length_mm + 10.0


def test_blade_bodies_stay_apart_through_the_fold_with_the_play_taken_up(specimen, spec):
    rock = clevis.play(spec)["rocking_deg"]
    assert clevis.play(spec)["axial_float_mm"] == pytest.approx(2 * spec.axial_gap_mm)
    assert rock == pytest.approx(math.degrees(2 * spec.axial_gap_mm / (2 * spec.lap_radius_mm)))
    for tilt in ((0.0, 0.0), (rock, 0.0), (0.0, -rock)):
        c = clevis.body_clearance(specimen, spec.fold * 50.0, tilt)
        assert c["distance_mm"] is not None and c["distance_mm"] > 1.0 and c["overlap_mm3"] < 1e-6
        assert c["outside_radius_mm"] > spec.lap_radius_mm + spec.tail_reach_mm       # the tail's own gaps are excluded


def _record(pred, **over):
    rec = json.loads(clevis_kit.template(pred))
    rec.update(print_printer="Bambu Lab P1S", print_material_family="PLA", print_filament_product="Eco Smart Standard PLA",
               print_nozzle_mm=0.4, print_layer_mm=0.2, print_walls=3, print_infill_fraction=1.0, print_slicer="Bambu Studio",
               clevis_print_orientation="kenarı üzerinde", pin_variant_mm=3.8, pin_diameter_a_mm=3.83, insertion_fit=fit.FITS[2],
               clip_installs=True, clip_retains=True, rotation_free=True, open_stop_seats=True, fold_reached_deg=102.0,
               cycle_count=50)
    rec.update(over)
    return json.dumps(rec, ensure_ascii=False)


def test_kit_record_is_an_observation_of_its_own_kit_only():
    pred = json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))
    out = clevis_kit.classify(clevis_kit.parse(_record(pred), pred), pred)
    assert out["evidence"] == "clevis_kit_observation" and not out["applied"] and not out["direct_for_metal"]
    assert not out["warnings"] and "tasarıma uygulanmaz" in out["label"]
    low = clevis_kit.classify(clevis_kit.parse(_record(pred, fold_reached_deg=60.0, open_stop_seats=False), pred), pred)
    assert len(low["warnings"]) == 2
    with pytest.raises(fit.RecordError):                                      # another kit's identity
        clevis_kit.parse(_record(pred, kit_design_sha256="0" * 64), pred)
    with pytest.raises(fit.RecordError):                                      # a pin this kit does not have
        clevis_kit.parse(_record(pred, pin_variant_mm=4.0), pred)
    with pytest.raises(fit.RecordError):
        clevis_kit.parse(_record(pred, fold_reached_deg=None), pred)
    f1s = (ROOT / "reports/prototype_13in_20261118/F1S_printed_pin_demo/deneme_kaydi.json").read_text(encoding="utf-8")
    with pytest.raises(fit.RecordError):                                      # the first print's record type
        clevis_kit.parse(f1s, pred)


def test_committed_package_matches_the_code_and_claims_no_observation_or_speed(ref, spec):
    for line in (KIT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, name = line.split("  ", 1)
        assert hashlib.sha256((KIT / name).read_bytes()).hexdigest() == h, name
    p = json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))
    assert p["kit_design_sha256"] == clevis_kit.kit_identity(ref, spec) and p["joint_sha256"] == clevis.identity(ref, spec)
    assert p["design_sha256"] == ref.identity and p["fold"]["open_overlap_mm3"] == 0.0 and p["fold"]["first_contact_deg"]
    tp = p["test_plan"]
    assert all(c["utilisation_with_safety_factor"] <= 1.0 for c in tp["checks"]) and tp["largest_tension_over_reference"] < 1.0
    assert tp["tension_steps_n"] == list(clevis_kit.TENSION_STEPS_N) and tp["stop_steps_n"] == list(clevis_kit.STOP_STEPS_N)
    assert p["physical_qualification"] is False and p["operating_envelope"] is None and p["rpm_limit"] is None
    assert p["pin_diameters_mm"] == list(clevis_kit.PIN_DIAMETERS_MM)
    assert p["reference_case"]["seated"] and p["reference_case"]["outer_blade_mass_g"] > 3.0      # the full outer blade
    assert p["fold"]["stop_engages"] and not p["fold"]["failed_poses_deg"]
    rec = json.loads((KIT / "spec.json").read_text(encoding="utf-8"))
    assert clevis.ClevisSpec(**rec["clevis"]) == spec
    assert pd.from_json(json.dumps(rec["reference_design"])).identity == ref.identity
    start = (KIT / "00_ONCE_BENI_OKU.md").read_text(encoding="utf-8")
    assert "İlk baskı: yalnız bu iki dosya" in start and "Fiziksel yeterlilik: yok" in start and "aktarılmaz" in start
    assert "dilimlenmedi" in start and "Motorla döndürmeyin" in start and "CAD önizlemesi" in start
    proto = (KIT / "DENEME_PROTOKOLU.md").read_text(encoding="utf-8")
    assert all(f"Soru {k}" in proto for k in (1, 2, 3, 4)) and "çalışma onayı değildir" in proto
    # the documents state the steps of predictions.json, who the weak part is, and that the reference load is not reached
    for steps in (tp["tension_steps_n"], tp["tension_steps_metal_pin_n"], tp["stop_steps_n"], tp["flap_steps_n"]):
        assert " → ".join(f"{x:.1f}".replace(".", ",") for x in steps) + " N" in proto, steps
    assert "bu deneme referans yüke ulaşmaz" in proto and "koruyucu gözlük" in proto and "pimin** sonucudur" in proto
    assert "Yalnız Ø4 metal pimle" in proto and "seçilmiş değer" in proto and "modelden türetilmiştir" not in proto
    assert "aktarılmaz" in (KIT / "MONTAJ.md").read_text(encoding="utf-8")
    names = {line.split("  ", 1)[1] for line in (KIT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()}
    assert {"3mf/01A_kucuk_parcalar.3mf", "3mf/01B_catal_ve_dil.3mf", "step/CT1_catal.step", "step/CT1_dil.step",
            "deneme_kaydi.json", "predictions.json", "spec.json"} <= names


def test_study_records_the_frontier_and_the_selected_joint_is_the_kit(ref, spec):
    js = json.loads((STUDY / "clevis_study.json").read_text(encoding="utf-8"))
    fin = js["finalists"]
    assert js["law_grid"]["candidates"] > 500 and js["law_grid"]["meeting_every_criterion"] == 0   # the frontier is real
    sel = js["selected"]
    assert sel["identity"] == clevis.identity(ref, spec)
    assert sel["rotor_sweep"]["clear"] and not sel["rotor_sweep"]["failed_poses_deg"]
    limits = {k: v["clear_to_deg"] for k, v in sel["play_limit"].items()}
    assert len(limits) == 7 and all(v is not None and v <= sel["sweep"]["clear_to_deg"] for v in limits.values()), limits
    assert limits["nominal"] == pytest.approx(sel["sweep"]["clear_to_deg"])
    fes = sel["fe_screening"]                                         # the contact solution belongs to this joint
    assert fes and fes["rpm_screening"] > 0 and fes["s1_at_reference_mpa"] > 0
    fe = json.loads((STUDY / "fe" / "fe_results.json").read_text(encoding="utf-8"))
    assert fe["kit_sha256"] == sel["identity"] and all(r.get("converged") and abs(r["force_balance_error_n"]) < 0.01 * r["force_n"]
                                                      for r in fe["runs"])
    assert fin["CT1-tab7"]["spec"]["tab_radius_mm"] == 7.0 and all(v["sweep"]["first_contact_deg"] for v in fin.values())
    assert not sel["sweep"]["failed_poses_deg"] and sel["sweep"]["open_overlap_mm3"] < 1e-3 and sel["sweep"]["stop_engages"]
    assert abs(sel["sweep"]["clear_to_deg"] - sel["sweep"]["law_travel_deg"]) < 8.0
    assert all(r["seated"] for r in sel["loads_by_rpm"])
    for name, rows in sel["body_clearance"].items():                 # an unresolved distance is not counted as clear
        assert all(r["distance_mm"] is not None for r in rows), name
    fin = js["finalists"]
    assert fin["CB-R24"]["law"]["edge_distance_mm"] > fin["CT1"]["law"]["edge_distance_mm"]
    assert fin["CT-R16"]["sweep"]["clear_to_deg"] < fin["CT1"]["sweep"]["clear_to_deg"] < fin["CT-R22"]["sweep"]["clear_to_deg"]


def test_cheek_root_charges_the_pin_couple_through_face_contact_on_one_cheek(joint, spec):
    # the tongue tilts in its slot, bears on one cheek at its outboard rim and on the root block through the tail;
    # the rim force bends that cheek as a cantilever from the root block
    base = {"rpm": 6000.0, "aero_included": True, "pin_force_inplane_n": 0.0, "stop_force_n": 0.0}

    def root(couple):
        return next(r for r in clevis.strength(joint, {**base, "pin_couple_nmm": couple}) if r["key"] == "cheek_root")["stress_mpa"]
    fr = joint["meta"]["frame"]
    width = min(spec.lap_radius_mm, fr["to_le_mm"] - spec.edge_clip_mm) + min(spec.lap_radius_mm, fr["to_te_mm"])
    face = 100.0 / (spec.lap_radius_mm + joint["meta"]["stop_lever_mm"])
    expect = 6.0 * face * (spec.lap_radius_mm + spec.wall_radius_mm) / (width * spec.cheek_mm ** 2)
    assert root(0.0) == 0.0 and root(100.0) == pytest.approx(expect, rel=1e-9)
    assert root(100.0) < 6.0 * 100.0 / (width * spec.cheek_mm ** 2)      # never more than the whole couple at the root


def test_tongue_net_section_and_shear_out_use_the_tab_that_carries_the_pin_load(joint, spec):
    # inboard of the pin the tongue is only the tab: its two ligaments beside the hole carry the whole pin load
    load = {"rpm": 6000.0, "aero_included": True, "pin_force_inplane_n": 100.0, "pin_couple_nmm": 0.0, "stop_force_n": 0.0}
    rows = {r["key"]: r["stress_mpa"] for r in clevis.strength(joint, load)}
    ligament = spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm
    assert ligament < 0.5 * spec.lap_radius_mm                           # far narrower than the lap disc
    assert rows["net_tongue"] == pytest.approx(100.0 / (2.0 * ligament * spec.tongue_mm))
    assert rows["shear_out_tongue"] == pytest.approx(100.0 / (2.0 * ligament * spec.tongue_mm))


# --- fold sweep logic: an unresolved pose is never clear (no CAD: the kernel is replaced by a table) -----------------
def _fake_sweep(monkeypatch, spec, overlap, stop=(20.0, 258.0)):
    """``overlap(angle)`` → volume, or None for an unresolved pose. Forward fold, design travel 100 deg."""
    monkeypatch.setattr(clevis, "outer_at", lambda joint, a, shape=None: float(a))
    monkeypatch.setattr(clevis, "contact", lambda o, b, volume_a=None: overlap(o))
    monkeypatch.setattr(clevis, "_stop_contact", lambda joint: stop)
    monkeypatch.setattr(clevis, "volume", lambda shape: 1000.0)
    joint = {"spec": spec, "inner": "inner", "outer": "outer", "meta": {"design_travel_deg": 100.0, "stop_tail_psi_deg": 270.0}}
    return clevis.sweep(joint, step_deg=2.0)


def _clean(a):
    return 2.0 * -a if a < 0 else (0.0 if a < 104.0 else 0.5 * (a - 104.0) + 0.02)


def test_sweep_stops_at_the_first_overlap_and_reports_the_stop_apart_from_interference(monkeypatch, spec):
    sw = _fake_sweep(monkeypatch, spec, _clean)
    assert 103.5 <= sw["clear_to_deg"] < 104.0 and sw["first_contact_deg"] == 104.0 and not sw["failed_poses_deg"]
    assert sw["open_overlap_mm3"] == 0.0 and sw["stop_engages"] and not sw["first_blocked_unresolved"]
    # the same backward overlap somewhere else than the tail on its wall is not the stop
    assert not _fake_sweep(monkeypatch, spec, _clean, stop=(5.0, 90.0))["stop_engages"]
    assert not _fake_sweep(monkeypatch, spec, _clean, stop=None)["stop_engages"]


def test_an_unresolved_pose_ends_the_free_range_and_is_never_read_as_clear(monkeypatch, spec):
    one = _fake_sweep(monkeypatch, spec, lambda a: None if a == 60.0 else _clean(a))
    assert one["clear_to_deg"] < 60.0 and 60.0 in one["failed_poses_deg"] and one["first_blocked_unresolved"]
    # the kernel fails all the way through the real contact: the range must not run to the sweep limit
    run = _fake_sweep(monkeypatch, spec, lambda a: None if a >= 96.0 else _clean(a))
    assert run["clear_to_deg"] < 96.0 and run["clear_to_deg"] != run["limit_checked_deg"] and len(run["failed_poses_deg"]) > 5
    # a failure in the refinement between the last clear pose and the first overlap also counts as blocked
    mid = _fake_sweep(monkeypatch, spec, lambda a: None if 102.0 < a < 104.0 else _clean(a))
    assert mid["clear_to_deg"] <= 102.0 and mid["failed_poses_deg"]
    opened = _fake_sweep(monkeypatch, spec, lambda a: None if a == 0.0 else _clean(a))
    assert opened["clear_to_deg"] == 0.0 and opened["open_overlap_mm3"] is None and 0.0 in opened["failed_poses_deg"]
    stuck = _fake_sweep(monkeypatch, spec, lambda a: 3.0 if a == 0.0 else _clean(a))
    assert stuck["clear_to_deg"] == 0.0 and stuck["open_overlap_mm3"] == 3.0
    assert not _fake_sweep(monkeypatch, spec, lambda a: None if a == -2.0 else _clean(a))["stop_engages"]


def test_contact_accepts_an_empty_intersection_only_when_the_cut_agrees(monkeypatch):
    b3d = pytest.importorskip("build123d")
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound
    box = lambda x: b3d.Pos(x, 0.0, 0.0) * b3d.Box(10.0, 10.0, 10.0)       # noqa: E731
    assert clevis.contact(box(0.0), box(12.0)) == 0.0                       # a gap: clear
    assert clevis.contact(box(0.0), box(10.0)) == pytest.approx(0.0, abs=1e-6)    # touching faces: no common volume, clear
    assert clevis.contact(box(0.0), box(8.0)) == pytest.approx(200.0)      # overlap
    assert clevis.blocked([None]) and clevis.blocked([0.0, 0.02]) and not clevis.blocked([0.0, 0.005])
    real = clevis._bool

    def silent(op, a, *more):                                # the kernel's silent failure: an empty intersection
        if op != "&":
            return real(op, a, *more)
        empty = TopoDS_Compound()
        BRep_Builder().MakeCompound(empty)
        return empty
    monkeypatch.setattr(clevis, "_bool", silent)
    assert clevis.contact(box(0.0), box(8.0)) is None        # the cut still loses 200 mm³: unresolved, not clear
    assert clevis.contact(box(0.0), box(12.0)) == 0.0        # and a real gap stays clear

    def fail(*a, **k):
        raise clevis.KernelFailure("x")
    monkeypatch.setattr(clevis, "_bool", fail)
    assert clevis.contact(box(0.0), box(12.0)) is None


def test_fold_limit_with_play_is_found_on_the_blade_bodies_at_the_wall_radius(specimen, swept, spec):
    rock = clevis.play(spec)["rocking_deg"]
    cases = {"nominal": ((0.0, 0.0), 0.0), "rock +u": ((rock, 0.0), 0.0), "axial -": ((0.0, 0.0), -spec.axial_gap_mm)}
    pl = clevis.play_limit(specimen, swept["clear_to_deg"], cases)
    assert pl["nominal"]["clear_to_deg"] == pytest.approx(swept["clear_to_deg"])       # the tongue is left out, not the edge
    for name, r in pl.items():
        assert r["clear_to_deg"] is not None and swept["clear_to_deg"] - 8.0 <= r["clear_to_deg"] <= swept["clear_to_deg"], name
    # just past the nominal limit the blade bodies themselves overlap: the contact lies outside the tongue
    past = clevis.contact(clevis.outer_at(specimen, spec.fold * (swept["first_contact_deg"] + 2.0), clevis.blade_only(specimen)),
                          specimen["inner"])
    assert past is None or past > clevis.OVERLAP_MM3


def test_stop_tail_and_pin_rows_follow_their_load_paths(joint, spec):
    m = joint["meta"]
    base = {"rpm": 0.0, "aero_included": True, "pin_force_inplane_n": 0.0, "pin_couple_nmm": 0.0, "stop_force_n": 0.0}
    row = lambda load, key: next(r for r in clevis.strength(joint, {**base, **load}) if r["key"] == key)["stress_mpa"]  # noqa: E731
    w = 2.0 * spec.tab_radius_mm * math.sin(math.radians(spec.tail_half_angle_deg))
    assert m["tail_root_width_mm"] == pytest.approx(w) and w < 6.0
    # the tail is a cantilever from the tab, loaded at the stop lever
    assert row({"stop_force_n": 10.0}, "stop_tail_bending") == pytest.approx(
        6.0 * 10.0 * (m["stop_lever_mm"] - spec.tab_radius_mm) / (spec.tongue_mm * w * w))
    assert row({"stop_force_n": 10.0}, "stop_tail_bending") > 10.0 * row({"stop_force_n": 10.0}, "stop_tail_root")
    assert m["stop_face_mm2"] == pytest.approx((spec.tail_reach_mm - spec.radial_gap_mm) * spec.tongue_mm)
    assert row({"stop_force_n": 10.0}, "stop_face") == pytest.approx(10.0 / m["stop_face_mm2"])
    # the pin couple reaches the pin rows too
    arm = spec.tongue_mm + 2.0 * spec.axial_gap_mm + spec.cheek_mm
    area = math.pi * spec.pin_diameter_mm ** 2 / 4.0
    assert row({"pin_couple_nmm": 90.0}, "pin_shear") == pytest.approx(90.0 / arm / area)
    assert row({"pin_couple_nmm": 90.0}, "pin_bending") == pytest.approx(32.0 * 45.0 / (math.pi * spec.pin_diameter_mm ** 3))
    # the neck is measured on the solid and is a real section: thinner than chord x tongue, wider than the hole ligaments
    fr = m["frame"]
    assert 2.0 * (spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm) * spec.tongue_mm * 0.5 < m["tongue_neck_mm2"] \
        < (fr["to_le_mm"] + fr["to_te_mm"]) * spec.thickness_mm
    assert row({"pin_force_inplane_n": 100.0}, "neck_tongue") == pytest.approx(100.0 / m["tongue_neck_mm2"])


def test_kit_identity_covers_fixtures_pins_and_steps_and_no_step_exceeds_the_model(ref, spec, joint, monkeypatch):
    kit, jid = clevis_kit.kit_identity(ref, spec), clevis.identity(ref, spec)
    assert kit != jid and len(kit) == 64
    checks = clevis_kit.step_checks(ref, spec, joint, 40.3)
    assert {c["key"] for c in checks} >= {"printed_pin_bending", "printed_pin_shear", "bearing_tongue", "net_tongue",
                                          "stop_tail_bending", "cheek_root"}
    assert all(0.0 < c["utilisation_with_safety_factor"] <= 1.0 for c in checks), checks
    pin = next(c for c in checks if c["key"] == "printed_pin_bending")
    assert pin["allowable_mpa"] == 20.0 and "çekme 40" in pin["step"]              # the upright printed pin, layer bonds
    monkeypatch.setattr(clevis_kit, "STOP_STEPS_N", (1.0, 20.0))
    assert clevis_kit.kit_identity(ref, spec) != kit and clevis.identity(ref, spec) == jid
    over = clevis_kit.step_checks(ref, spec, joint, 40.3)
    assert any(c["utilisation_with_safety_factor"] > 1.0 and c["key"] == "stop_tail_bending" for c in over)
    monkeypatch.setattr(clevis, "CLAMP_MM", clevis.CLAMP_MM + 1.0)
    assert clevis_kit.kit_identity(ref, spec) != kit


def test_a_record_past_the_protocols_thresholds_is_flagged():
    pred = json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))
    flags = lambda **over: clevis_kit.classify(clevis_kit.parse(_record(pred, **over), pred), pred)["warnings"]   # noqa: E731
    assert not flags() and not flags(damage_observed="   ")
    assert any("kalıcı uzama" in w for w in flags(tension_max_n=40.0, tension_residual_mm=0.5))
    assert any("bildirilmedi" in w for w in flags(tension_max_n=40.0))
    assert any("Eksenel boşluk" in w for w in flags(end_play_total_mm=1.4))
    assert any("arttı" in w for w in flags(end_play_total_mm=0.5, end_play_after_mm=0.8))
    assert any("serbest dönmüyor" in w for w in flags(rotation_free=False))
    assert any("Klips" in w for w in flags(clip_retains=False))
    assert any("Pim geçmesi" in w for w in flags(insertion_fit=fit.FITS[1]))
    assert any("en büyük adımının" in w for w in flags(stop_max_n=30.0))
    assert any("beyan edilenden farklı" in w for w in flags(print_material_family="ASA"))
    assert any("Hasar" in w for w in flags(damage_observed="yanak kökünde çatlak"))


def test_thrust_on_the_tilted_axis_lowers_the_seating_and_loads_the_pin_with_a_couple(joint, spec):
    fr = joint["meta"]["frame"]
    dry, wet = clevis.loads(joint, 6000.0), clevis.loads(joint, 6000.0, thrust_n=2.0, aero_radius_mm=124.0)
    # thrust T at (0, y_a, P_z): its moment about the pin is ((y_a - P_y) T, P_x T, 0); about n that is n_x (y_a - P_y) T,
    # forward, so it works against the seating of a forward-folding joint
    arm = 124.0 - fr["P"][1]
    assert fr["n"][0] > 0.2 and spec.fold == 1
    assert wet["seating_moment_nmm"] - dry["seating_moment_nmm"] == pytest.approx(-fr["n"][0] * arm * 2.0, rel=1e-9)
    assert wet["seated"] and wet["pin_couple_nmm"] > dry["pin_couple_nmm"] + 0.9 * 2.0 * arm * fr["n"][2]
