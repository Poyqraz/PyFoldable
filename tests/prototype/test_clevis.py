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
    assert n @ np.array([0.0, 1.0, 0.0]) == 0.0 and n[0] > 0.2      # normal to the span; tilted toward the chord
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


def _axis_along_the_bed_normal(sp, key, printed):
    """The hinge axis of a specimen part that ends up along the bed normal, measured on the solids: the printed
    part's height equals the part's extent along exactly one hinge axis."""
    bb = (sp["meta"]["location"].inverse() * sp[key]).bounding_box()
    close = [k for k, ext in enumerate((bb.size.X, bb.size.Y, bb.size.Z)) if abs(ext - printed.bounding_box().size.Z) < 1e-3]
    assert len(close) == 1, close
    return close[0]


def test_specimen_prints_on_flat_faces_and_its_fixtures_stay_off_the_knuckle(specimen, spec):
    inner, outer = clevis.print_oriented(specimen)
    axes = clevis.print_layer_axes(spec)                               # plates: clevis on edge (u), tongue flat (w)
    assert (_axis_along_the_bed_normal(specimen, "inner", inner), _axis_along_the_bed_normal(specimen, "outer", outer)) == (
        axes["clevis"]["axis"], axes["tongue"]["axis"]) == (0, 2)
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
    # the CT1 package is archived: its joint is still reproduced by the code; its kit identity and record schema are
    # the ones it was issued with (schema /1, before the per-trial load records)
    assert p["joint_sha256"] == clevis.identity(ref, spec) and p["kit_design_sha256"].startswith("c94aa763f6f1")
    assert p["kit_design_sha256"] == clevis_kit.kit_identity(ref, spec)      # the archived kit's identity is still what the code gives
    assert "record_schema" not in p and json.loads((KIT / "deneme_kaydi.json").read_text(encoding="utf-8"))["schema"] == clevis_kit.SCHEMA_V1
    assert p["design_sha256"] == ref.identity and p["fold"]["open_overlap_mm3"] == 0.0 and p["fold"]["first_contact_deg"]
    tp = p["test_plan"]
    assert all(c["utilisation_with_safety_factor"] <= 1.0 for c in tp["checks"]) and tp["largest_tension_over_reference"] < 1.0
    assert tp["tension_steps_n"] == [20.0, 40.0] and tp["stop_steps_n"] == [1.0, 2.0, 4.0, 6.0]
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
def _fake_sweep(monkeypatch, spec, overlap, stop=(20.0, 258.0), to_contact=False):
    """``overlap(angle)`` → volume, or None for an unresolved pose. Forward fold, design travel 100 deg."""
    monkeypatch.setattr(clevis, "outer_at", lambda joint, a, shape=None: float(a))
    monkeypatch.setattr(clevis, "contact", lambda o, b, volume_a=None: overlap(o))
    monkeypatch.setattr(clevis, "_stop_contact", lambda joint: stop)
    monkeypatch.setattr(clevis, "volume", lambda shape: 1000.0)
    joint = {"spec": spec, "inner": "inner", "outer": "outer", "meta": {"design_travel_deg": 100.0, "stop_tail_psi_deg": 270.0}}
    return (clevis.sweep_to_contact if to_contact else clevis.sweep)(joint, step_deg=2.0)


def _clean(a):
    return 2.0 * -a if a < 0 else (0.0 if a < 104.0 else 0.5 * (a - 104.0) + 0.02)


def test_sweep_stops_at_the_first_overlap_and_reports_the_stop_apart_from_interference(monkeypatch, spec):
    sw = _fake_sweep(monkeypatch, spec, _clean)
    assert 103.5 <= sw["clear_to_deg"] < 104.0 and sw["first_contact_deg"] == 104.0 and not sw["failed_poses_deg"]
    assert sw["open_overlap_mm3"] == 0.0 and sw["stop_engages"] and not sw["first_blocked_unresolved"]
    # the same backward overlap somewhere else than the tail on its wall is not the stop
    assert not _fake_sweep(monkeypatch, spec, _clean, stop=(5.0, 90.0))["stop_engages"]
    assert not _fake_sweep(monkeypatch, spec, _clean, stop=None)["stop_engages"]


def test_sweep_to_contact_looks_past_the_law_and_stops_at_the_first_blocked_pose(monkeypatch, spec):
    """A specimen with a print flat folds well past the law's angle. One pass, no pose solved twice, none past the
    first contact (each pose of a blended specimen takes many seconds on the kernel)."""
    seen = []

    def late(first):
        def overlap(a):
            seen.append(a)
            return 2.0 * -a if a < 0 else (0.0 if a < first else 1.0)
        return overlap
    sw = _fake_sweep(monkeypatch, spec, late(150.0), to_contact=True)
    assert 149.5 <= sw["clear_to_deg"] < 150.0 and sw["first_contact_deg"] == 150.0 and not sw["failed_poses_deg"] and sw["stop_engages"]
    assert max(seen) == 150.0 and len(seen) == len(set(seen)) and sw["limit_checked_deg"] == 172.0
    assert sw["rows"][-1][0] == 150.0                                         # the rows end at the first blocked pose
    seen.clear()                                                              # the contact inside the law's window: found the same way
    assert _fake_sweep(monkeypatch, spec, late(104.0), to_contact=True)["first_contact_deg"] == 104.0 and max(seen) == 104.0
    free = _fake_sweep(monkeypatch, spec, late(999.0), to_contact=True)      # no contact in the whole window: said so, not invented
    assert free["first_contact_deg"] is None and free["clear_to_deg"] == free["limit_checked_deg"] == 172.0
    seen.clear()                                                              # an unresolved pose ends the range there
    broken = _fake_sweep(monkeypatch, spec, lambda a: (seen.append(a), None if a == 60.0 else late(150.0)(a))[1], to_contact=True)
    assert broken["clear_to_deg"] < 60.0 and 60.0 in broken["failed_poses_deg"] and broken["first_blocked_unresolved"] and max(seen) == 60.0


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


# --- the pull limit depends on the pin: at 34d53a5 a printed-pin record at 60 or 80 N carried no warning ------------
def _pull_flags(out):
    return [w for w in out["warnings"] if "çekme" in w.lower() or "pim türü" in w.lower()]


@pytest.mark.parametrize("pin, force, flagged", [
    ("basılı PLA Ø3,8", 40.0, False), ("basılı PLA Ø3,8", 60.0, True), ("basılı PLA Ø3,8", 80.0, True),
    (None, 40.0, False), (None, 80.0, True), ("metal Ø4", 80.0, True), ("metal Ø4", 81.0, True)])
def test_archived_ct1_record_above_the_printed_pin_step_is_never_unexceptional(pin, force, flagged):
    # schema /1 names the pin in free text only: above the printed-pin step the hardware cannot be confirmed
    pred = json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))
    rec = clevis_kit.parse(_record(pred, load_test_pin=pin, tension_max_n=force, tension_residual_mm=0.0), pred)
    assert bool(_pull_flags(clevis_kit.classify(rec, pred))) == flagged


def _pred2():
    """Predictions of a kit with the per-trial record schema (the CT1 numbers, the /2 schema)."""
    pred = json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))
    return {**pred, "record_schema": clevis_kit.SCHEMA}


def _record2(pred, trials, **over):
    rec = json.loads(clevis_kit.template(pred))
    rec.update(print_printer="Bambu Lab P1S", print_material_family="PLA", print_filament_product="Eco Smart Standard PLA",
               print_nozzle_mm=0.4, print_layer_mm=0.2, print_walls=3, print_infill_fraction=1.0, print_slicer="Bambu Studio",
               clevis_print_orientation="kenarı üzerinde", pin_variant_mm=3.8, pin_diameter_a_mm=3.83, insertion_fit=fit.FITS[2],
               clip_installs=True, clip_retains=True, rotation_free=True, open_stop_seats=True, fold_reached_deg=102.0,
               cycle_count=50, load_trials=trials)
    rec.update(over)
    return json.dumps(rec, ensure_ascii=False)


def _trial(test="çekme", pin="basılı", force=40.0, **over):
    t = {"test": test, "pin_type": pin, "pin_nominal_mm": 3.8 if pin == "basılı" else 4.0 if pin == "metal" else None,
         "pin_measured_mm": 3.83 if pin == "basılı" else 3.99 if pin == "metal" else None, "force_n": force,
         "residual_mm": 0.0 if test == "çekme" else None}
    t.update(over)
    return t


@pytest.mark.parametrize("pin, force, n_flags", [
    ("basılı", 40.0, 0), ("basılı", 40.5, 1), ("basılı", 60.0, 1), ("basılı", 80.0, 1),
    ("metal", 60.0, 0), ("metal", 80.0, 0), ("metal", 81.0, 1),
    (None, 30.0, 1), (None, 80.0, 2)])                       # unknown hardware is flagged; above 40 N it also exceeds
def test_pull_limit_follows_the_pin_of_each_trial(pin, force, n_flags):
    pred = _pred2()
    out = clevis_kit.classify(clevis_kit.parse(_record2(pred, [_trial(pin=pin, force=force)]), pred), pred)
    assert len(_pull_flags(out)) == n_flags, out["warnings"]
    assert len(out["trials"]) == 1 and not out["applied"]                      # the observation is kept, with its flag


def test_hardware_can_change_between_trials_and_each_trial_is_judged_on_its_own():
    pred = _pred2()
    judge = lambda trials: clevis_kit.classify(clevis_kit.parse(_record2(pred, trials), pred), pred)   # noqa: E731
    assert not _pull_flags(judge([_trial(force=20.0), _trial(force=40.0), _trial(pin="metal", force=60.0), _trial(pin="metal", force=80.0)]))
    back = judge([_trial(pin="metal", force=80.0), _trial(force=60.0)])       # back to the printed pin, above its step
    assert len(_pull_flags(back)) == 1 and "Deneme 2" in _pull_flags(back)[0] and "40" in _pull_flags(back)[0]
    assert back["trials"][1]["Kuvvet [N]"] == "60" and "sınır" in back["trials"][1]["Durum"]      # not relabelled as metal
    assert back["trials"][0]["Durum"] == "uyarı yok"
    other = judge([_trial(test="stop", force=6.0, residual_mm=None), _trial(test="stop", force=7.0, residual_mm=None),
                   _trial(test="pim ekseni", force=2.0, residual_mm=None, deflection_mm=1.4),
                   _trial(test="pim ekseni", force=2.5, residual_mm=None)])
    assert [("sınır" in r["Durum"]) for r in other["trials"]] == [False, True, False, True]
    # a broken printed pin is the pin's result, and a pull without its residual length is incomplete
    pin = judge([_trial(force=40.0, damaged_part="pim", damage="pim ortadan kırıldı")])
    assert any("pimin sonucudur" in w for w in pin["warnings"])
    assert any("kalıcı uzama bildirilmedi" in w for w in judge([_trial(force=20.0, residual_mm=None)])["warnings"])
    assert any("eşiğinin üstünde" in w for w in judge([_trial(force=20.0, residual_mm=0.4)])["warnings"])
    assert any("çapı" in w for w in judge([_trial(pin="metal", force=60.0, pin_nominal_mm=3.0)])["warnings"])
    # the table row of a trial names every flag of that trial: a reader of the table alone must not see a clean row
    flagged = judge([_trial(force=20.0, residual_mm=0.4), _trial(force=20.0, residual_mm=None), _trial(force=20.0, damaged_part="dil", damage="çatlak"),
                     _trial(test="stop", force=4.0, residual_mm=None, stop_held=False), _trial(test="stop", force=4.0, residual_mm=None),
                     _trial(force=20.0, pin_measured_mm=4.2), _trial(test="stop", force=4.0, residual_mm=None, stop_held=True, lever_mm=40.0, repeats=3)])
    status = [r["Durum"] for r in flagged["trials"]]
    assert ["eşiği aşıldı" in status[0], "bildirilmedi" in status[1], "hasar (dil)" in status[2], "stop tutmadı" in status[3],
            "stop sonucu bildirilmedi" in status[4], "nominalden farklı" in status[5]] == [True] * 6 and status[6] == "uyarı yok"
    assert flagged["trials"][0]["Tekrar"] == "yazılmadı" and "yazılmadı" in flagged["trials"][0]["Kol [mm]"]    # nothing filled in silently
    assert flagged["trials"][6]["Tekrar"] == 3 and "yazılmadı" not in flagged["trials"][6]["Kol [mm]"]
    with pytest.raises(ValueError):                                              # a package with an unknown record schema is not guessed
        clevis_kit.classify(clevis_kit.parse(_record2(pred, []), pred), {**pred, "record_schema": "pyfoldable.prototype.clevis_trial/9"})


def test_stop_and_pin_axis_trials_are_judged_by_their_moment_about_the_pin_not_by_force_alone():
    """Reproduced on the issued CT4 numbers: 6 N toward the stop at a 100 mm arm (600 N.mm against a 242 N.mm budget) and
    1 N along the pin at 100 mm (100 against 40 N.mm) carried no warning: only the force was checked."""
    pred = _pred2()                                                    # CT1 numbers: tab lever 40.3 mm, stop to 6 N, pin axis to 2 N
    tab = pred["geometry"]["tab_lever_mm"]
    judge = lambda trials: clevis_kit.classify(clevis_kit.parse(_record2(pred, trials), pred), pred)   # noqa: E731
    stop = lambda **kw: _trial(**{"test": "stop", "force": 6.0, "residual_mm": None, "stop_held": True, **kw})   # noqa: E731
    axis = lambda force, **kw: _trial(test="pim ekseni", force=force, residual_mm=None, **kw)           # noqa: E731
    out = judge([stop(lever_mm=tab), stop(lever_mm=tab + 0.1), stop(lever_mm=100.0), stop(), stop(lever_mm=10.0, force=7.0),
                 axis(2.0, lever_mm=tab), axis(1.0, lever_mm=100.0), axis(1.0, lever_mm=20.0), axis(1.0)])
    status = [r["Durum"] for r in out["trials"]]
    assert status[0] == "uyarı yok"                                    # the protocol's own load at its own arm: exactly the budget
    assert "moment sınırı" in status[1] and "moment sınırı" in status[2]                       # a longer arm, the same force
    assert "kol yazılmadı" in status[3] and "moment sınırı" not in status[3]                  # unknown arm: said, not assumed away
    assert "sınır 6 N aşıldı" in status[4] and "moment sınırı" not in status[4]               # over in force, under in moment
    assert status[5] == "uyarı yok" and "moment sınırı" in status[6] and status[7] == "uyarı yok" and "kol yazılmadı" in status[8]
    moments = [r["Moment [N·mm]"] for r in out["trials"]]
    assert moments[0].startswith("241,8") and moments[2].startswith("600") and "varsayıldı" in moments[3] and moments[6].startswith("100")
    warned = " ".join(out["warnings"])
    assert "Deneme 3" in warned and "600" in warned and "241,8" in warned and "Deneme 7" in warned and "Deneme 4" in warned
    assert len(out["trials"]) == 9 and not out["applied"]             # every observation is kept, with its flag
    # a span-wise pull is collinear with the pin: its arm is not a bending arm, whatever the distance to the load point
    pull = judge([_trial(pin="metal", force=80.0, lever_mm=100.0), _trial(pin="metal", force=80.0, off_axis_deg=5.0),
                  _trial(pin="metal", force=80.0, off_axis_deg=0.0), stop(lever_mm=tab, off_axis_deg=20.0)])
    assert pull["trials"][0]["Durum"] == "uyarı yok" and pull["trials"][0]["Moment [N·mm]"] == "—"
    assert "hattı sapmış" in pull["trials"][1]["Durum"] and pull["trials"][2]["Durum"] == "uyarı yok"   # a stated misalignment: its side load
    assert "yön" in pull["trials"][3]["Durum"]                         # a load direction away from the protocol's: not validated
    # different hardware per trial, the same rule
    mixed = judge([_trial(test="stop", pin="metal", force=6.0, residual_mm=None, stop_held=True, lever_mm=100.0),
                   _trial(test="stop", pin=None, force=2.0, residual_mm=None, stop_held=True, lever_mm=tab)])
    assert "moment sınırı" in mixed["trials"][0]["Durum"] and mixed["trials"][1]["Durum"] == "pim türü bilinmiyor"
    # the loading and unloading readings of a trial are part of the record: kept, bounded, and counted
    read = judge([axis(1.0, lever_mm=tab, readings=[[0.0, 0.0], [0.25, 0.9], [0.5, 1.5], [1.0, 2.4], [0.5, 1.6], [0.0, 0.1]])])
    assert read["trials"][0]["Okuma sayısı"] == 6 and read["trials"][0]["Durum"] == "uyarı yok"
    over = judge([axis(1.0, lever_mm=tab, readings=[[0.0, 0.0], [3.0, 5.0]])])                 # a reading above the stated largest force
    assert "okumalarda" in over["trials"][0]["Durum"]
    # ... and the trial is judged on that larger force (3 N against the 2 N step and its moment), shown as stated
    assert "sınır 2 N aşıldı" in over["trials"][0]["Durum"] and "moment sınırı aşıldı" in over["trials"][0]["Durum"]
    assert over["trials"][0]["Kuvvet [N]"] == "1 (okumalarda 3)" and over["trials"][0]["Moment [N·mm]"].startswith(f"{3.0 * tab:.1f}".replace(".", ","))
    for bad in ([[0.0]], [[0.0, 0.0, 0.0]], [["a", 1.0]], [[-1.0, 0.0]], [[0.0, 0.0]] * 61, "0,0", [[float("nan"), 0.0]]):
        with pytest.raises(fit.RecordError):
            clevis_kit.parse(_record2(pred, [axis(1.0, readings=bad)]), pred)
    with pytest.raises(fit.RecordError):
        clevis_kit.parse(_record2(pred, [stop(off_axis_deg=120.0)]), pred)


def test_malformed_load_trials_are_refused_and_the_old_fields_are_not_part_of_the_new_schema():
    pred = _pred2()
    for bad in ("tek satır", [_trial(test="burulma")], [_trial(pin="çelik")], [_trial(force=-1.0)], [_trial(force=None)],
                [{**_trial(), "onay": True}], [_trial()] * 41, [_trial(pin_measured_mm=40.0)], [_trial(damaged_part="motor")],
                ["çekme"]):
        with pytest.raises(fit.RecordError):
            clevis_kit.parse(_record2(pred, bad), pred)
    with pytest.raises(fit.RecordError):                                      # the one-pin-for-everything field is gone
        clevis_kit.parse(_record2(pred, [], tension_max_n=60.0), pred)
    with pytest.raises(fit.RecordError):                                      # and a /1 record is not a /2 record
        clevis_kit.parse(_record(json.loads((KIT / "predictions.json").read_text(encoding="utf-8"))), pred)
    assert json.loads(clevis_kit.template(pred))["load_trials"] == [] and json.loads(clevis_kit.template(pred))["schema"] == clevis_kit.SCHEMA
    assert clevis_kit.classify(clevis_kit.parse(_record2(pred, []), pred), pred)["trials"] == []


def test_centrifugal_load_has_a_small_component_along_the_tilted_pin(joint, spec):
    # the field is Ω²(x, y, 0) dm: its chord-wise part m Ω² x_cg is carried along a pin that is tilted toward the chord
    ld = clevis.loads(joint, 6000.0)
    fr, o = joint["meta"]["frame"], clevis.mass_properties(joint)["outer"]
    om2 = (6000.0 * clevis.RPM) ** 2
    along = om2 * o.mass_g / 1e6 * o.cg_mm[0] * fr["n"][0]             # g·mm → kg·m
    assert 1.0 < along < 3.0 and ld["pin_axial_force_n"] == pytest.approx(-along, rel=0.15)
    shaft = clevis.frame(joint["design"], clevis.with_spec(spec, axis="shaft"))
    assert shaft["n"][0] == 0.0                                        # no such component with a shaft-parallel pin


# --- blended skin: cheeks and root inside a locally thickened section ------------------------------------------------
B = dict(skin="blended", tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5)


def test_new_fields_leave_ct1_its_identity_and_a_blended_joint_gets_its_own(ref, spec):
    assert clevis.identity(ref, spec).startswith("03bb91cae741")       # the committed CT1 joint
    assert clevis.identity(ref, clevis.with_spec(spec, zone_in_mm=20.0)) == clevis.identity(ref, spec)   # unused by plates
    b = clevis.with_spec(spec, name="B", **B)
    assert clevis.identity(ref, b) != clevis.identity(ref, clevis.with_spec(b, zone_in_mm=20.0)) != clevis.identity(ref, spec)
    assert clevis.validate(ref, clevis.with_spec(spec, skin="fairing")) and clevis.validate(ref, clevis.with_spec(b, rim_cheek_mm=0.0))


def test_scaled_section_keeps_camber_and_trailing_edge_and_scales_the_thickness(ref):
    from pyfoldable.prototype import cad
    base, thick = cad.section_points(ref, 99.0), clevis.scaled_section(ref, 99.0, None, 2.0)
    assert np.allclose(clevis.scaled_section(ref, 99.0), base, atol=1e-12)          # scale 1 is the reference section
    n = (len(base) + 1) // 2
    cam = lambda s: 0.5 * (s[:n] + s[::-1][:n])                                     # noqa: E731
    assert np.allclose(cam(thick), cam(base), atol=1e-9)                            # same camber line
    t0 = np.linalg.norm(base[:n] - base[::-1][:n], axis=1)
    t1 = np.linalg.norm(thick[:n] - thick[::-1][:n], axis=1)
    assert t1.max() == pytest.approx(2.0 * t0.max(), rel=0.02)                      # twice as thick where it is thickest
    assert t1[0] == pytest.approx(t0[0], abs=1e-9) and t1[1] < 1.05 * t0[1] + 1e-9  # the trailing edge is unchanged


def test_zone_scale_is_smooth_local_and_as_thick_as_the_knuckle_at_the_pin(ref, spec):
    b = clevis.with_spec(spec, name="B", **B)
    fr = clevis.frame(ref, b)
    scale, pts = clevis.zone_scale(ref, b, fr)
    # each station gets the scale it needs; the sections differ along the span, so the scales need not be ordered.
    # What is ordered is the section itself: thinner at the rim than at the pin (checked on the pin line below)
    assert pts[0][1] == pts[-1][1] == 1.0 and 1.0 < pts[4][1] <= pts[3][1]
    assert max(pts[1][1], pts[2][1], pts[3][1]) < 1.15 * min(pts[1][1], pts[2][1], pts[3][1])      # one knuckle, three stations
    assert scale(b.hinge_radius_mm + pts[0][0] - 1.0) == scale(b.hinge_radius_mm + pts[-1][0] + 1.0) == 1.0
    r = np.linspace(b.hinge_radius_mm + pts[0][0], b.hinge_radius_mm + pts[-1][0], 400)
    s = np.array([scale(x) for x in r])
    assert s.min() >= 1.0 and np.abs(np.diff(s)).max() < 0.03                       # no step along the span
    # at the pin the section holds the whole knuckle on both sides of the hinge plane
    def thinner_side(v):
        sec = clevis.scaled_section(ref, b.hinge_radius_mm + v, None, scale(b.hinge_radius_mm + v)) - fr["P"]
        u, w = sec @ fr["e1"], sec @ fr["n"]
        m = len(sec) // 2
        return min(np.interp(0.0, u[:m + 1][::-1], w[:m + 1][::-1]), -np.interp(0.0, u[m:], w[m:]))
    assert 0.5 * b.thickness_mm - 1e-6 <= thinner_side(0.0) < 0.5 * b.thickness_mm + 0.2
    # at the wall radius it holds the slot and the rim cheek, and is thinner than the knuckle
    slot = 0.5 * b.tongue_mm + b.axial_gap_mm
    assert slot + b.rim_cheek_mm - 1e-6 <= thinner_side(b.wall_radius_mm) < 0.5 * b.thickness_mm - 0.3
    rep, flat = clevis.surface_report(ref, b), clevis.surface_report(ref, spec)
    assert flat["abrupt_step_mm"] == pytest.approx(0.5 * (spec.thickness_mm - flat["reference_thickness_at_pin_mm"])) and flat["abrupt_step_mm"] > 1.2
    assert rep["abrupt_step_mm"] == 0.0 and 1.0 < rep["smooth_deviation_mm"] < 3.0 and 0.15 < rep["max_thickness_ratio"] < 0.30
    assert rep["affected_span_mm"] == pytest.approx(pts[-1][0] - pts[0][0]) and "not an unchanged airfoil" in rep["note"]


@pytest.fixture(scope="module")
def blended(ref, spec):
    pytest.importorskip("build123d")
    return clevis.build(ref, clevis.with_spec(spec, name="B", **B))


def test_blended_joint_has_nothing_proud_of_its_section_and_still_stops_and_folds(blended, ref):
    b, m = blended["spec"], blended["meta"]
    for key in ("inner", "outer"):
        assert len(blended[key].solids()) == 1 and blended[key].is_valid()
    # both bodies lie inside the thickened blade: nothing stands proud of that surface
    scale, _ = clevis.zone_scale(ref, b, m["frame"])
    from pyfoldable.prototype import cad
    hull = clevis._zone_loft(ref, cad._radii(ref, ref.hub_radius_mm - 1.5, ref.planform.tip_radius_mm, 3.0), clevis._root_chord(ref), scale)
    for key in ("inner", "outer"):
        assert clevis.volume(clevis._bool("-", blended[key], hull)) < 0.02 * blended[key].volume, key
    # cheeks: as thick as designed at the pin, never thinner than the cut-off, and a band well inside the chord
    band = m["cheek_band_uv_mm"]
    assert band[5][0] > -m["frame"]["to_le_mm"] and band[2][0] < m["frame"]["to_te_mm"] and band[2][0] - band[5][0] > 15.0
    w, t = m["cheek_root_wt_mm"]
    assert w > 15.0 and b.cheek_min_mm < t <= b.cheek_mm + 0.3
    assert m["cheek_net_mm2"] > 2.0 * (15.0 - b.hole_diameter_mm) * b.cheek_min_mm
    vo = clevis.volume(blended["outer"])
    assert clevis.contact(clevis.outer_at(blended, 0.0), blended["inner"], vo) == 0.0
    assert clevis.contact(clevis.outer_at(blended, 45.0), blended["inner"], vo) == 0.0
    back = clevis.contact(clevis.outer_at(blended, -1.0), blended["inner"], vo)
    where = clevis._stop_contact(blended)
    assert back > 1.0 and abs(where[0] - (b.lap_radius_mm + 0.5 * b.tail_reach_mm)) < 1.5 and abs(where[1] - 258.0) < 8.0
    assert clevis.blocked([clevis.contact(clevis.outer_at(blended, 110.0), blended["inner"], vo)])
    ld = clevis.loads(blended, 6000.0)
    assert ld["seated"] and ld["seating_moment_nmm"] / ld["pin_force_inplane_n"] > 0.9       # lever in mm
    rows = {r["key"]: r["stress_mpa"] for r in clevis.strength(blended, ld)}
    assert rows["net_cheeks"] == pytest.approx(ld["pin_force_inplane_n"] / m["cheek_net_mm2"]) and rows["cheek_root"] > 0.0


def test_admissible_play_combines_float_and_rocking_without_adding_their_maxima(spec):
    fr = {"to_le_mm": 12.08, "to_te_mm": 18.30}
    poses = clevis.admissible_play({"spec": spec, "meta": {"frame": fr}})
    assert len(poses) == 1 + 26 + 4 + 8 and poses["nominal"]["shift_w_mm"] == 0.0
    gap, Rt, tail = spec.axial_gap_mm, spec.lap_radius_mm, spec.lap_radius_mm + spec.tail_reach_mm
    edge, tab = 12.08 - spec.edge_clip_mm, spec.tab_radius_mm
    # the corners count too: where the cheeks' fold-side edge meets the lap circle, the lap circle's diagonal and
    # the tab's (a pose bounded on the axes alone pushed these through the cheeks: the path check showed overlap)
    pts = [(0.0, Rt), (0.0, -tail), (-edge, 0.0), (18.30, 0.0), (-edge, math.sqrt(Rt ** 2 - edge ** 2)),
           (Rt * math.cos(0.8), Rt * math.sin(0.8)), (-tab * math.cos(0.6), -tab * math.sin(0.6)),
           (tab * math.cos(0.6), -tab * math.sin(0.6)),
           # the tongue's own leading-edge corner, beyond the cheeks' clip when open: folded, it lies under a cheek
           (-12.08, math.sqrt(Rt ** 2 - 12.08 ** 2))]
    for name, p in poses.items():
        rx, ry = (math.radians(a) for a in p["tilt"])
        worst = max(abs(p["shift_w_mm"] + rx * v - ry * u) for u, v in pts)
        assert worst <= 0.955 * gap, name                # no tongue point leaves its gap (0.95, and the grid's step)
    full = poses["w+1 rx+0 ry+0"]                                                   # all the float: no rocking left
    assert full["shift_w_mm"] == pytest.approx(0.95 * gap) and full["tilt"] == (0.0, 0.0)
    rock = poses["w+0 rx+1 ry+0"]                                                   # the tail's longer arm bounds it
    assert math.radians(rock["tilt"][0]) * tail == pytest.approx(0.95 * gap)
    both = poses["w+1 rx+1 ry+0"]
    assert both["shift_w_mm"] < full["shift_w_mm"] and both["tilt"][0] < rock["tilt"][0]   # shared, not added
    assert poses["radial +v"]["shift_uv_mm"] == (0.0, spec.hole_clearance_mm)


def test_a_package_needs_a_clean_free_range_and_ignores_poses_past_the_first_contact():
    ok = {"open_overlap_mm3": 0.0, "stop_engages": True, "first_contact_deg": 100.0, "failed_poses_deg": []}
    assert clevis_kit.sweep_faults(ok) == []
    assert clevis_kit.sweep_faults({**ok, "failed_poses_deg": [140.0]}) == []       # cannot be reached: listed, not a fault
    for bad in ({"failed_poses_deg": [60.0]}, {"failed_poses_deg": [-2.0]}, {"failed_poses_deg": [100.0]}, {"open_overlap_mm3": None},
                {"open_overlap_mm3": 0.5}, {"stop_engages": False}, {"first_contact_deg": None, "failed_poses_deg": [140.0]}):
        assert clevis_kit.sweep_faults({**ok, **bad}), bad


def _fe_run(force, zones, **over):
    return {"converged": True, "equilibrium": {"residual_force_ratio": 1e-6, "residual_moment_ratio": 1e-5}, "load": {"force_n": force, "bc": "pilot"},
            "stress": {z: {"s1": [v, 1.0, 2.0, 3.0]} for z, v in zones.items()}, **over}


FE_MAT = {"materials": {"exploratory_allowables": {"in_plane_mpa": 40.0}}}


def test_fe_screening_takes_the_highest_tensile_peak_of_the_reference_runs_wherever_it_is():
    """The first screening looked at the tongue hole only; the blended cheeks then carried the highest stress unseen."""
    def fresh():
        return {**FE_MAT, "derived": {"reference": {"pin_force_n": 230.0, "pull_ref": "pull230"}},
                "runs": {"pull230": _fe_run([0.0, 230.0, 0.0], {"tongue_hole_side": 24.0, "cheek_hole_pos": 43.0, "cheek_hole_neg": 39.0, "pin": 99.0,
                                                                "tongue_hole": 80.0, "cheek_root_outer_fibre_pos": 70.0}),
                         "combined_ref": _fe_run([8.0, 230.0, 3.0], {"tongue_hole_side": 26.0, "stop_wall": 41.0}),
                         "pull80": _fe_run([0.0, 80.0, 0.0], {"tongue_hole_side": 60.0})}}
    fe = fresh()
    peak = clevis_kit.fe_peak(fe["runs"]["pull230"])
    assert (peak["zone"], peak["s1_mpa"], peak["at_mm"]) == ("cheek_hole", 43.0, [1.0, 2.0, 3.0])      # not the pin, not the contact patch
    s = clevis_kit.fe_screening(fe)
    assert (s["zone"], s["run"], s["s1_mpa"], s["reference_pin_force_n"]) == ("cheek_hole", "pull230", 43.0, 230.0)
    assert s["rpm_screening"] == pytest.approx(6000.0 * math.sqrt(40.0 / (2.0 * 43.0)))
    fe["runs"]["combined_ref"]["stress"]["stop_wall"]["s1"][0] = 50.0                                   # the combined case governs
    assert clevis_kit.fe_screening(fe)["zone"] == "stop_wall" and clevis_kit.fe_screening(fe)["run"] == "combined_ref"
    fe["runs"]["combined_ref"]["converged"] = False                                                     # a failed run is not used
    assert clevis_kit.fe_screening(fe)["run"] == "pull230"
    fe["runs"]["pull230"]["equilibrium"]["residual_moment_ratio"] = 0.05                                # unbalanced reference pull: no figure
    assert clevis_kit.fe_screening(fe) is None and clevis_kit.fe_screening({"runs": []}) is None and clevis_kit.fe_screening(None) is None
    assert not clevis_kit.fe_run_ok({"converged": True, "error": "x"}) and not clevis_kit.fe_run_ok(None)
    assert not clevis_kit.fe_run_ok({**_fe_run([0.0, 1.0, 0.0], {}), "converged": "false"})            # only a real True converged
    # why a run has no solution is read from its record: a solver failure and an outside interruption are told apart
    died = "RuntimeError: MapdlExitedError: connection terminated | MAPDL errors: {} | last completed: no substep"
    assert clevis_kit.fe_failure({"error": died.format("none logged")}) == ("interrupted", "")
    assert clevis_kit.fe_failure({"error": died.format("Solution not converged at time 1.025 (load step 2 substep 1). Run terminated.")}) == (
        "solver", "Solution not converged at time 1.025 (load step 2 substep 1). Run terminated.")
    assert clevis_kit.fe_failure({"error": "no licence"}) == ("other", "no licence") and clevis_kit.fe_failure(None)[0] == "other"
    # the figure needs its basis: the named run at the reference force, and a declared allowable
    wrong = fresh()
    wrong["derived"]["reference"]["pull_ref"] = "pull80"
    assert clevis_kit.fe_screening(wrong) is None
    for allow in (None, 0.0, -5.0, float("nan")):
        bad = fresh()
        bad["materials"] = {"exploratory_allowables": {"in_plane_mpa": allow}}
        assert clevis_kit.fe_screening(bad) is None, allow
    # a NaN in one zone does not hide the real peak of another
    nan = fresh()
    nan["runs"]["pull230"]["stress"] = {"tongue_hole_side": {"s1": [float("nan"), 0, 0, 0]}, "cheek_hole_pos": {"s1": [43.0, 1.0, 2.0, 3.0]},
                                        "tail_root": {"s1": [True, 0, 0, 0]}}
    assert clevis_kit.fe_peak(nan["runs"]["pull230"])["s1_mpa"] == 43.0


FE_MAT2 = {"materials": {"exploratory_allowables": {"in_plane_mpa": 40.0, "interlayer_mpa": 20.0}}}
LARGE = {"solver_settings": {"analysis": "static, large displacement (NLGEOM,ON): the dead load moves with the tab hole"}}
STEEL5, PLA48 = {"material": "steel", "diameter_mm": 5.0, "radial_clearance_mm": 0.1}, {"material": "pla", "diameter_mm": 4.8, "radial_clearance_mm": 0.2}
FE_GEO = {"print": {"clevis": {"axis": 0}, "tongue": {"axis": 0}, "pin": {"axis": 2}}}        # the file's print frames (CT4)
FLAT_TONGUE = {"clevis": 0, "tongue": 2, "pin": 2}                                           # CT1's axes: wrong for this file


def _fe_run2(force, zones, pin=STEEL5, pin_zone=(0.0, 0.0), tab=0.3, **over):
    """A run of the second contact model. ``zones``: {zone: (in-plane tension, across-layer tension, across-layer
    compression, shear on the layer plane)}; ``pin_zone``: (across-layer tension, shear) in the pin."""
    def entry(v):
        return {"s1": [max(v[0], v[1]), 1.0, 2.0, 3.0], "s_in_plane_max": [v[0], 1.0, 2.0, 3.0], "s_across_layers_max": [v[1], 4.0, 5.0, 6.0],
                "s_across_layers_min": [v[2], 0.0, 0.0, 0.0], "tau_interlayer_max": [v[3], 7.0, 8.0, 9.0]}
    stress = {z: entry(v) for z, v in zones.items()}
    stress["pin"] = {"s_across_layers_max": [pin_zone[0], 0.0, 0.0, 1.0], "tau_interlayer_max": [pin_zone[1], 0.0, 0.0, 1.0]}
    return {"converged": True, "equilibrium": {"residual_force_ratio": 1e-6, "residual_moment_ratio": 1e-5}, "load": {"force_n": force, "bc": "pilot"},
            "stress": stress, "pin": pin, "layer_axis": {"clevis": 0, "tongue": 0, "pin": 2}, "friction": 0.2, "material_model": "isotropic",
            "mesh": {"h_contact_mm": 0.6}, "tab": {"along_load_mm": tab}, **LARGE, **over}


def test_fe_demands_are_judged_in_the_material_axes_and_only_against_the_values_the_file_declares():
    """One comparison of a principal peak with the 40 MPa in-plane value missed that 16 MPa of tension across the layers
    is a larger share of the 20 MPa declared for that direction."""
    allow = (40.0, 20.0)
    run = _fe_run2([0.0, 207.0, 0.0], {"cheek_hole_pos": (28.0, 16.1, -31.0, 9.0), "cheek_hole_neg": (24.0, 12.0, -35.0, 11.0),
                                       "tongue_hole_side": (27.0, 3.0, -8.0, 4.0)})
    d = clevis_kit.fe_demands(run, allow)
    assert (d["in_plane_tension"]["mpa"], d["across_layer_tension"]["mpa"], d["across_layer_compression"]["mpa"], d["interlayer_shear"]["mpa"]) == (
        28.0, 16.1, -35.0, 11.0)
    g = d["governing"]
    assert (g["criterion"], g["zone"], g["allowable_mpa"], g["at_mm"]) == ("across_layer_tension", "cheek_hole", 20.0, [4.0, 5.0, 6.0])
    assert g["ratio_to_allowable"] == pytest.approx(16.1 / 20.0) and "governing" in d and "pin_across_layer_tension" not in d   # metal pin
    # an upright printed pin is pulled across its layers by bending: it is judged too, and can govern
    printed = clevis_kit.fe_demands(_fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (6.0, 3.0, -5.0, 2.0)}, pin=PLA48, pin_zone=(18.0, 6.0)), allow)
    assert printed["governing"]["criterion"] == "pin_across_layer_tension" and printed["governing"]["ratio_to_allowable"] == pytest.approx(0.9)
    assert printed["pin_interlayer_shear"]["mpa"] == 6.0
    # no layer axes (the first contact model), a missing stress entry or a NaN: not judged, never guessed
    assert clevis_kit.fe_demands({k: v for k, v in run.items() if k != "layer_axis"}, allow) is None
    broken = _fe_run2([0.0, 207.0, 0.0], {"cheek_hole_pos": (28.0, 16.1, -31.0, 9.0)})
    del broken["stress"]["cheek_hole_pos"]["tau_interlayer_max"]
    assert clevis_kit.fe_demands(broken, allow) is None and clevis_kit.fe_demands(None, allow) is None
    nan = _fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (6.0, 3.0, -5.0, 2.0)}, pin=PLA48, pin_zone=(float("nan"), 6.0))
    assert clevis_kit.fe_demands(nan, allow) is None
    # screening at the reference loads: the governing ratio, with the speed squared
    fe = {**FE_MAT2, "geometry": FE_GEO, "derived": {"reference": {"pin_force_n": 207.0, "pull_ref": "pull207"}},
          "runs": {"pull207": run, "combined_ref": _fe_run2([8.0, 207.0, 3.0], {"tail_root": (30.0, 2.0, -4.0, 5.0)})}}
    s = clevis_kit.fe_directional_screening(fe)
    assert s["runs_used"] == ["pull207", "combined_ref"] and s["runs_missing"] == []
    alone = clevis_kit.fe_directional_screening({**fe, "runs": {"pull207": run}})                       # the pull alone: said, not hidden
    assert alone["runs_used"] == ["pull207"] and alone["runs_missing"] == ["combined_ref"]
    # a run solved with other layer axes than its file states (the original defect) is not judged, nor is a file without frames
    assert clevis_kit.fe_directional_screening({**fe, "runs": {"pull207": {**run, "layer_axis": FLAT_TONGUE}}}) is None
    assert clevis_kit.fe_directional_screening({k: v for k, v in fe.items() if k != "geometry"}) is None
    assert clevis_kit.fe_directional_screening({**fe, "runs": {"pull207": {**run, "friction": 0.4}}}) is None      # a sensitivity run is no reference
    assert clevis_kit.fe_run_demands(fe, "pull207")["governing"]["zone"] == "cheek_hole" and clevis_kit.fe_run_demands(fe, "none") is None
    assert clevis_kit.fe_run_demands({**fe, "runs": {"pull207": {**run, "layer_axis": FLAT_TONGUE}}}, "pull207") is None
    assert (s["run"], s["criterion"], s["zone"], s["demand_mpa"], s["allowable_mpa"]) == ("pull207", "across_layer_tension", "cheek_hole", 16.1, 20.0)
    assert s["rpm_screening"] == pytest.approx(6000.0 * math.sqrt(1.0 / (2.0 * 16.1 / 20.0))) and s["demands"]["interlayer_shear"]["mpa"] == 11.0
    fe["runs"]["combined_ref"]["stress"]["tail_root"]["s_in_plane_max"][0] = 36.0                       # 0.9 > 0.805: the combined case governs
    assert clevis_kit.fe_directional_screening(fe)["criterion"] == "in_plane_tension"
    assert clevis_kit.fe_directional_screening({**fe, "materials": {"exploratory_allowables": {"in_plane_mpa": 40.0}}}) is None   # one value only
    old = {**fe, "runs": {"pull207": {k: v for k, v in run.items() if k != "layer_axis"}}}
    assert clevis_kit.fe_directional_screening(old) is None and clevis_kit.fe_directional_screening(None) is None


def test_fe_step_checks_use_the_pin_each_test_uses_and_name_the_unsolved_ones():
    """The stop and pin-axis steps of a printed-pin protocol were checked with steel-pin runs, and the 2.53 mm quoted
    for 1 N along the pin was the steel-pin value. A step is solved only with its own hardware."""
    z = {"cheek_hole_pos": (15.0, 3.0, -9.0, 2.0)}
    pla47, pla49 = {**PLA48, "diameter_mm": 4.7, "radial_clearance_mm": 0.25}, {**PLA48, "diameter_mm": 4.9, "radial_clearance_mm": 0.15}
    fe = {**FE_MAT2, "geometry": {**FE_GEO, "pin_diameter_mm": 5.0, "printed_pin_diameters_mm": [4.7, 4.8, 4.9]}, "runs": {
        # the right pin and load, solved with the flat tongue's axes: it does not stand for the step
        "pla480_flap1_flat_axes": _fe_run2([0.0, 0.0, 1.0], z, pin=PLA48, pin_zone=(1.0, 1.0), layer_axis=FLAT_TONGUE),
        # printed-pin pull: all three pins; the loosest carries the highest ratio; a finer mesh of one pin does not hide it
        "pla480_pull40": _fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (6.0, 3.0, -5.0, 2.0)}, pin=PLA48, pin_zone=(5.0, 2.0), tab=0.45),
        "pla480_pull40_fine": _fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (5.0, 3.0, -5.0, 2.0)}, pin=PLA48, pin_zone=(4.0, 2.0), tab=0.46,
                                       mesh={"h_contact_mm": 0.4}),
        "pla470_pull40": _fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (7.0, 9.0, -5.0, 2.0)}, pin=pla47, pin_zone=(6.0, 2.0), tab=0.55),
        "pla490_pull40": _fe_run2([0.0, 40.0, 0.0], {"cheek_hole_pos": (5.0, 2.0, -5.0, 2.0)}, pin=pla49, pin_zone=(4.0, 2.0), tab=0.35),
        # stop: one printed pin only; the steel run with the same load must not stand in for the others
        "pla480_stop242": _fe_run2([6.005, 0.0, 0.0], {"tail_root": (12.0, 1.0, -2.0, 3.0)}, pin=PLA48, pin_zone=(8.0, 3.0), tab=0.9),
        "stop242": _fe_run2([6.005, 0.0, 0.0], {"tail_root": (1.0, 1.0, -2.0, 3.0)}, tab=0.8),
        # along the pin: only the steel pin was solved: the printed-pin step is unsolved, whatever the steel run says
        "flap1": _fe_run2([0.0, 0.0, 1.0], {"cheek_root_pos": (11.0, 2.0, -3.0, 1.0)}, tab=2.53),
        # metal-pin pull, and runs that are not the base model
        "pull80": _fe_run2([0.0, 80.0, 0.0], z, tab=0.285),
        "pull80_mu04": _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}, friction=0.4),
        "pull80_zero": _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}, pin={**STEEL5, "diameter_mm": 5.2, "radial_clearance_mm": 0.0}),
        "pull80_ortho": _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}, material_model="orthotropic"),
        "pull80_smalldisp": _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)},
                                     solver_settings={"analysis": "static, small displacement (NLGEOM,OFF)"}),
        "pull80_short": _fe_run2([0.0, 80.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}),
        "pull80_legacy": {**_fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}), "load": {"force_n": [0.0, 80.0, 0.0], "bc": "legacy"}},
        "pull80_first_model": {k: v for k, v in _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}).items() if k != "layer_axis"},
        "pull80_failed": _fe_run2([0.0, 80.0, 0.0], {"cheek_hole_pos": (39.0, 19.0, -9.0, 2.0)}, converged=False)}}
    checks = {c["step"]: c for c in clevis_kit.fe_step_checks(fe, tab_lever_mm=40.3, flap_n=1.0)}
    assert list(checks) == ["çekme 40 N, basılı pim", "stop 6 N, basılı pim", "pim eksenine paralel 1 N, basılı pim", "çekme 80 N, metal pim"]
    pull = checks["çekme 40 N, basılı pim"]
    assert (pull["run"], pull["pin_type"], pull["pins_solved_mm"], pull["pins_missing_mm"]) == ("pla470_pull40", "basılı", [4.7, 4.8, 4.9], [])
    assert (pull["criterion"], pull["demand_mpa"], pull["allowable_mpa"]) == ("across_layer_tension", 9.0, 20.0)
    assert pull["utilisation_with_safety_factor"] == pytest.approx(2.0 * 9.0 / 20.0)
    assert pull["tab_along_load_mm"] == {"4.7": 0.55, "4.8": 0.46, "4.9": 0.35} and pull["displacement_range_mm"] == [0.35, 0.55]   # the fit moves the reading
    assert pull["pin_across_layer_tension_mpa"] == 6.0 and pull["interlayer_shear_mpa"] == 2.0 and pull["across_layer_compression_mpa"] == -5.0
    stop = checks["stop 6 N, basılı pim"]
    assert (stop["run"], stop["pins_solved_mm"], stop["pins_missing_mm"], stop["zone"]) == ("pla480_stop242", [4.8], [4.7, 4.9], "pin")
    assert stop["criterion"] == "pin_across_layer_tension" and stop["demand_mpa"] == 8.0 and stop["displacement_range_mm"] == [0.9, 0.9]
    assert stop["in_plane_tension_mpa"] == 12.0                       # the body's own demand stays on the row (8 / 20 of the pin governs 12 / 40)
    axis = checks["pim eksenine paralel 1 N, basılı pim"]
    assert axis["run"] is None and axis["utilisation_with_safety_factor"] is None and axis["pins_missing_mm"] == [4.7, 4.8, 4.9]
    metal = checks["çekme 80 N, metal pim"]
    assert (metal["run"], metal["pin_type"], metal["demand_mpa"], metal["criterion"]) == ("pull80", "metal", 15.0, "in_plane_tension")
    assert clevis_kit.fe_step_checks(None, 40.3, flap_n=1.0) == [] and clevis_kit.fe_step_checks({**fe, "materials": {}}, 40.3, flap_n=1.0) == []
    with pytest.raises(TypeError):                                                                              # the kit's own step must be given
        clevis_kit.fe_step_checks(fe, 40.3)
    # a step the contact solution does not carry stops the package; an unsolved step does not (it is shown as unsolved)
    assert clevis_kit.fe_refusals({"checks": list(checks.values())}) == [] and clevis_kit.fe_refusals(None) == []
    over = {**pull, "utilisation_with_safety_factor": 1.01}
    assert clevis_kit.fe_refusals({"checks": [over, axis]}) == [over]
    assert clevis_kit.fe_refusals({"checks": [{**pull, "utilisation_with_safety_factor": float("nan")}]})        # not a number: refused
    # what a package takes from a file: only its own joint's, each displacement from the very runs behind its check
    fe["geometry"]["kit_sha256"] = "a" * 64
    assert clevis_kit.contact_summary(fe, "b" * 64, 40.3, 2.0, 1.0, "src") is None
    cs = clevis_kit.contact_summary(fe, "a" * 64, 40.3, 2.0, 1.0, "src")
    assert cs["joint_sha256"] == "a" * 64 and cs["force_n"] == 80.0 and cs["tab_displacement_mm"] == 0.285
    assert "flap" not in cs                                                                                     # no printed-pin run: no value, not the steel one
    fe["runs"]["pla480_flap1"] = _fe_run2([0.0, 0.0, 1.0], {"cheek_root_pos": (11.0, 2.0, -3.0, 1.0)}, pin=PLA48, pin_zone=(1.0, 0.5), tab=2.9)
    cs = clevis_kit.contact_summary(fe, "a" * 64, 40.3, 2.0, 1.0, "src")
    assert cs["flap"]["deflection_mm"] == [2.9, 2.9] and cs["flap"]["pin_type"] == "basılı" and cs["flap"]["pins_missing_mm"] == [4.7, 4.9]
    assert clevis_kit.contact_faults(cs, "a" * 64) == [] and clevis_kit.contact_faults(None, "a" * 64) == []
    assert "kimliğine ait değil" in clevis_kit.contact_faults(cs, "b" * 64)[0]                                  # another joint's solution
    assert "kimliğine ait değil" in clevis_kit.contact_faults({"checks": []}, "a" * 64)[0]                      # or one that names none
    refused = clevis_kit.contact_faults({**cs, "checks": [over]}, "a" * 64)
    assert len(refused) == 1 and "çekme 40 N, basılı pim" in refused[0] and "üstünde" in refused[0]


def test_print_layer_axes_follow_the_print_transform_of_each_part(spec):
    """The contact model's layer axes were a constant written for CT1's flat tongue; CT4's tongue prints on its edge."""
    plates = clevis.print_layer_axes(spec)
    assert (plates["clevis"]["axis"], plates["tongue"]["axis"], plates["pin"]["axis"]) == (0, 2, 2)      # CT1: clevis on its edge, tongue flat
    assert plates["clevis"]["bed_normal_hinge"] == [1.0, 0.0, 0.0] and plates["tongue"]["bed_normal_hinge"] == [0.0, 0.0, 1.0]
    blended = clevis.print_layer_axes(clevis.with_spec(spec, name="B", **B))
    assert (blended["clevis"]["axis"], blended["tongue"]["axis"], blended["pin"]["axis"]) == (0, 0, 2)   # both bodies on the edge flat
    assert blended["tongue"]["bed_normal_hinge"] == [1.0, 0.0, 0.0] and blended["tongue"]["turn_about_v_deg"] == -90.0
    back = clevis.print_layer_axes(clevis.with_spec(spec, name="Bb", **{**B, "fold": -1, "pin_x_mm": 3.0}))   # the other edge down
    assert back["clevis"]["bed_normal_hinge"] == [-1.0, 0.0, 0.0] and back["clevis"]["axis"] == 0
    # the stated normal is the hinge-frame vector that the print rotation turns into the bed normal (+z)
    for axes in (plates, blended, back):
        for part in axes.values():
            th = math.radians(part["turn_about_v_deg"])
            x, _, z = part["bed_normal_hinge"]
            assert (x * math.cos(th) + z * math.sin(th), -x * math.sin(th) + z * math.cos(th)) == pytest.approx((0.0, 1.0), abs=1e-12)


def test_play_is_bounded_over_the_whole_tongue_because_folding_brings_all_of_it_under_the_cheeks(spec):
    """Open, a blended cheek covers the tongue only inside its band; folded 90 deg, the tongue's trailing-edge side
    lies under the cheeks. A pose bounded on the open footprint alone overlapped along the fold path."""
    b = clevis.with_spec(spec, name="B", **B)
    band = [(-12.9, -19.8), (6.9, -19.8), (8.9, 0.0), (2.6, 19.5), (-9.3, 19.5), (-11.7, 0.0)]
    joint = {"spec": b, "meta": {"frame": {"to_le_mm": 12.08, "to_te_mm": 18.30}, "cheek_band_uv_mm": band}}
    pts = clevis.play_footprint(joint)
    u, v = pts.T
    tail = np.abs(np.degrees(np.arctan2(u, -v))) <= b.tail_half_angle_deg
    body = pts[~tail]
    assert len(body) > 1000 and np.hypot(*body.T).max() <= b.lap_radius_mm + 1e-9
    assert body[:, 0].max() > 16.0 and body[:, 0].min() < -11.9                               # the tongue across the whole blade
    assert -12.08 - 1e-9 <= body[:, 0].min() and body[:, 0].max() <= 18.30 + 1e-9             # and nothing beyond its edges
    assert not ((body[:, 1] < -0.5) & (np.hypot(*body.T) > b.tab_radius_mm + 1e-9)).any()    # inboard: the tab only (and the tail)
    assert np.hypot(*pts[tail].T).max() == pytest.approx(b.lap_radius_mm + b.tail_reach_mm)
    gap, corner = b.axial_gap_mm, (15.0, 8.0)                                                # a tongue point outside the open band
    assert np.hypot(*corner) < b.lap_radius_mm and corner[0] > 8.9
    for name, p in clevis.admissible_play(joint).items():
        rx, ry = (math.radians(a) for a in p["tilt"])
        assert np.abs(p["shift_w_mm"] + rx * v - ry * u).max() <= 0.95 * gap + 1e-9, name
        assert abs(p["shift_w_mm"] + rx * corner[1] - ry * corner[0]) <= 0.955 * gap, name


# --- the selected derivative: its package, its study and its contact solutions belong together ----------------------
STUDY2 = ROOT / "reports/prototype_13in_20261118/clevis_surface_strength_20261127"
# the recorded decision; without one the tests below fail on their own files, and the rest of the module still runs
SEL = (json.loads((STUDY2 / "clevis_study.json").read_text(encoding="utf-8")).get("selected") or {}).get("name", "none")
KIT2 = ROOT / f"reports/prototype_13in_20261118/{SEL}_clevis_specimen"


def _sel(ref):
    rec = json.loads((KIT2 / "spec.json").read_text(encoding="utf-8"))
    assert pd.from_json(json.dumps(rec["reference_design"])).identity == ref.identity
    return clevis.ClevisSpec(**rec["clevis"])


def _fe(name):
    return json.loads((STUDY2 / f"fe_{name.lower()}" / "fe_cases.json").read_text(encoding="utf-8"))


def test_issued_selected_package_is_a_frozen_archive_at_protocol_1_and_separates_printed_and_metal_pin_trials(ref):
    """The kit as first issued. It is not regenerated: its contact-solution block is the first model's (principal
    stress; steel-pin runs behind the stop and pin-axis steps) and stays as issued. The updated package of the same
    parts is checked against the code below."""
    for line in (KIT2 / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, name = line.split("  ", 1)
        assert hashlib.sha256((KIT2 / name).read_bytes()).hexdigest() == h, name
    s = _sel(ref)
    p = json.loads((KIT2 / "predictions.json").read_text(encoding="utf-8"))
    assert s.skin == "blended" and s.name == SEL != "CT1" and s.pin_diameter_mm == 5.0
    assert p["kit_design_sha256"] == clevis_kit.kit_identity(ref, s, 1) and p["joint_sha256"] == clevis.identity(ref, s)
    assert p["kit_design_sha256"].startswith("b18c479d89c6") and "protocol_revision" not in p
    assert p["record_schema"] == clevis_kit.SCHEMA and p["pin_diameters_mm"] == [4.7, 4.8, 4.9] == list(clevis_kit.printed_pins(s))
    assert p["physical_qualification"] is False and p["operating_envelope"] is None and p["rpm_limit"] is None
    assert clevis_kit.sweep_faults(p["fold"]) == [] and p["fold"]["open_overlap_mm3"] == 0.0             # clean over its free range
    assert p["surface"]["skin"] == "blended" and p["surface"]["abrupt_step_mm"] == 0.0 and p["surface"]["smooth_deviation_mm"] > 1.0
    tp = p["test_plan"]
    assert all(c["utilisation_with_safety_factor"] <= 1.0 for c in tp["checks"]) and tp["largest_tension_over_reference"] < 1.0
    assert p["reference_case"]["seated"] and p["reference_case"]["seating_moment_nmm"] / p["reference_case"]["pin_force_n"] > 1.2
    checks = p["contact_solution"]["checks"]                 # as issued: principal peaks of the first model, none refused
    assert len(checks) == 4 and all(c["run"] and "s1_mpa" in c for c in checks) and clevis_kit.fe_refusals(p["contact_solution"]) == []
    # protocol 1 of this kit and the plates kit keep the steps they were issued with
    assert tp["flap_steps_n"] == list(clevis_kit.flap_steps(s, 1)) == [0.25, 0.5, 1.0] and clevis_kit.flap_steps(clevis.ClevisSpec()) == (0.5, 1.0, 2.0)
    assert tp["stop_steps_n"] == list(clevis_kit.stop_steps(s, 1)) == [1.0, 2.0, 4.0, 6.0]
    tpl = json.loads((KIT2 / "deneme_kaydi.json").read_text(encoding="utf-8"))
    assert tpl["schema"] == clevis_kit.SCHEMA and tpl["load_trials"] == [] and "tension_max_n" not in tpl
    # the committed kit's own record: a printed-pin pull above its step is flagged, the same pull with the metal pin is not
    out = clevis_kit.classify(clevis_kit.parse(_record2(p, [_trial(pin="basılı", force=60.0, pin_nominal_mm=4.8, pin_measured_mm=4.82),
                                                           _trial(pin="metal", force=60.0, pin_nominal_mm=5.0, pin_measured_mm=4.99)],
                                                      pin_variant_mm=4.8, pin_diameter_a_mm=4.82), p), p)
    flags = _pull_flags(out)
    assert len(flags) == 1 and "Deneme 1" in flags[0] and len(out["trials"]) == 2
    proto = (KIT2 / "DENEME_PROTOKOLU.md").read_text(encoding="utf-8")
    form = (KIT2 / "BASKI_VE_DENEME_KAYDI.md").read_text(encoding="utf-8")
    start = (KIT2 / "00_ONCE_BENI_OKU.md").read_text(encoding="utf-8")
    assert "`load_trials`" in proto and "pin_type" in proto and "Yalnız Ø5 mm metal pimle" in proto and "garanti edilmez" in proto
    assert "pimin** sonucudur" in proto and "bu deneme referans yüke ulaşmaz" in proto and "numunenin katlanması rotoru" in proto
    assert "temas başlangıcıdır" in proto and "koruyucu gözlük" in proto and "Ø4,70" in start and "değiştirilmemiş kanat profili değildir" in start
    assert "Bu mafsalın temas çözümü" in proto and "bakılacak yer" in proto and "düğüm tepe değerleridir" in proto
    assert "Pim türü" in form and "Yük denemeleri" in form and "dilimlenmedi" in start and "aktarılmaz" in start
    names = {line.split("  ", 1)[1] for line in (KIT2 / "SHA256SUMS").read_text(encoding="utf-8").splitlines()}
    assert {"3mf/01A_kucuk_parcalar.3mf", "3mf/01B_catal_ve_dil.3mf", f"step/{SEL}_catal.step", f"step/{SEL}_dil.step",
            f"stl/{SEL}_pim_D4.80_1centik.stl", "deneme_kaydi.json", "predictions.json", "spec.json"} <= names


def test_study_binds_candidates_fold_checks_and_contact_solutions_to_the_packaged_joint(ref):
    s = _sel(ref)
    cands = json.loads((STUDY2 / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    assert len(cands) >= 20 and all(not c["reason"] and c["sweep"]["stop_engages"] and c["sweep"]["open_overlap_mm3"] == 0.0 for c in cands.values())
    assert cands["CT1"]["identity"].startswith("03bb91cae741") and cands[SEL]["identity"] == clevis.identity(ref, s)
    ct1, new = cands["CT1"], cands[SEL]
    assert ct1["surface"]["abrupt_step_mm"] > 1.2 and new["surface"]["abrupt_step_mm"] == 0.0             # the surface
    assert new["seating"]["lever_mm"] > 2.5 * ct1["seating"]["lever_mm"] and ct1["seating"]["ratio_to_friction"]["0.3"] < 1.0 < new["seating"]["ratio_to_friction"]["0.3"]
    rows = lambda c: {r["key"]: r["stress_mpa"] for r in c["strength_6000"]}                             # noqa: E731
    assert rows(new)["bearing_tongue"] < rows(ct1)["bearing_tongue"] and rows(new)["pin_bending"] < rows(ct1)["pin_bending"]
    assert new["sweep"]["clear_to_deg"] < ct1["sweep"]["clear_to_deg"]                                   # the travel it costs
    sel = json.loads((STUDY2 / "clevis_study.json").read_text(encoding="utf-8"))["selected"]
    assert sel["identity"] == clevis.identity(ref, s)
    assert sel["rotor_sweep"]["clear"] and not sel["sweep"]["failed_poses_deg"] and sel["sweep"]["stop_engages"]
    summ = sel["play_limit_summary"]
    assert summ["poses"] == 39 and not summ["unresolved_or_blocked"] and summ["lowest_deg"] <= summ["nominal_deg"] == pytest.approx(sel["sweep"]["clear_to_deg"])
    assert "not a proof" in summ["note"] and not sel["path_check"]["blocked"]
    assert sel["specimen_sweep"]["clear_to_deg"] != sel["sweep"]["clear_to_deg"] and "not the full rotor" in sel["specimen_note"]
    aero = json.loads((STUDY2 / "aero_zone.json").read_text(encoding="utf-8"))
    assert aero["joint_sha256"] == sel["identity"] and aero["physical_qualification"] is False


def test_contact_solutions_decided_the_third_round_and_the_record_says_what_they_found(ref):
    """CT2 was selected on the hand rows; its contact solutions put the highest stress in the blended cheeks and at the
    stop pocket. It stays in the record as rejected, and the selection is not called stronger than CT1 unless it is."""
    cands = json.loads((STUDY2 / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    fe = {k: _fe(k) for k in ("CT1", "CT2", SEL)}
    assert SEL != "CT2" and all(fe[k]["geometry"]["kit_sha256"] == cands[k]["identity"] for k in fe)
    good = [r for r in fe[SEL]["runs"].values() if clevis_kit.fe_run_ok(r)]
    assert len(good) >= 8
    scr = {k: clevis_kit.fe_screening(v) for k, v in fe.items()}
    assert scr["CT1"]["zone"] == "tongue_hole_side" and scr["CT2"]["zone"] in ("cheek_hole", "stop_wall")   # what the hand rows missed
    assert scr["CT2"]["rpm_screening"] < scr["CT1"]["rpm_screening"] and scr[SEL]["rpm_screening"] > scr["CT2"]["rpm_screening"]
    pull = lambda k: fe[k]["runs"][fe[k]["derived"]["reference"]["pull_ref"]]["stress"]                    # noqa: E731
    hole = lambda k: max(pull(k)[z]["s1"][0] for z in ("cheek_hole_pos", "cheek_hole_neg"))                # noqa: E731
    assert hole(SEL) < 0.75 * hole("CT2") and cands[SEL]["sections_mm2"]["cheek_net"] > 1.25 * cands["CT2"]["sections_mm2"]["cheek_net"]
    readme = (STUDY2 / "README.md").read_text(encoding="utf-8")
    stronger = scr[SEL]["rpm_screening"] > scr["CT1"]["rpm_screening"]
    assert ("**not stronger than CT1**" in readme) != stronger and "CT2 is rejected for that reason" in readme
    assert "Physical qualification is false" in readme and "None of these is an operating limit" in readme


def test_blended_specimen_keeps_the_outer_root_whole_and_both_parts_stand_on_the_edge_flat(ref, spec):
    pytest.importorskip("build123d")
    b = clevis.with_spec(spec, name="B", **B)
    sp = clevis.specimen(ref, b)
    inner, outer = clevis.print_oriented(sp)
    axes = clevis.print_layer_axes(b)                                  # blended: both parts on edge, layers stack along the chord
    assert (_axis_along_the_bed_normal(sp, "inner", inner), _axis_along_the_bed_normal(sp, "outer", outer)) == (
        axes["clevis"]["axis"], axes["tongue"]["axis"]) == (0, 0)
    for part in (inner, outer):
        bb = part.bounding_box()
        assert bb.min.Z == pytest.approx(0.0, abs=1e-6) and bb.size.X < b.thickness_mm + 2.5     # standing on the edge flat
    assert "both parts" in sp["meta"]["print_base"]
    # not cut at the tongue's lower face: the outer blade's root keeps its material below the tongue
    hinge = sp["meta"]["location"].inverse() * sp["outer"]
    assert hinge.bounding_box().min.Z < -0.5 * b.tongue_mm - 0.5
    assert sp["meta"]["tab_lever_mm"] > b.wall_radius_mm + 10.0


# ------------------------------------------------------------------------------- protocol revision 2 of the same parts
def test_protocol_revision_2_is_another_identity_of_the_same_parts_and_adds_low_steps(ref):
    s, plates = _sel(ref), clevis.ClevisSpec()
    issued = json.loads((KIT2 / "predictions.json").read_text(encoding="utf-8"))["kit_design_sha256"]
    # unnamed, a kit is the one first issued: code written for the issued kit keeps producing it
    assert clevis_kit.kit_identity(ref, s) == clevis_kit.kit_identity(ref, s, 1) == issued != clevis_kit.kit_identity(ref, s, 2)
    assert clevis_kit.kit_identity(ref, plates) == clevis_kit.kit_identity(ref, plates, 2)        # a plates kit was only issued at 1
    assert clevis_kit.protocol_of(plates, 2) == 1 and clevis_kit.protocol_of(s) == 1 and clevis_kit.protocol_of(s, 2) == 2 == clevis_kit.PROTOCOL
    with pytest.raises(ValueError):
        clevis_kit.protocol_of(s, 3)
    assert clevis_kit.load_plan(s) == clevis_kit.load_plan(s, 1) != clevis_kit.load_plan(s, 2)
    plan = clevis_kit.load_plan(s, 2)
    assert plan["flap_steps_n"] == [0.1, 0.25, 0.5, 0.75, 1.0] and plan["stop_steps_n"] == [0.25, 0.5, 1.0, 2.0, 4.0, 6.0]
    assert plan["tension_steps_n"] == [20.0, 40.0] and plan["tension_steps_metal_pin_n"] == [60.0, 80.0]
    # low steps were added; the largest step of each test did not grow
    assert max(plan["flap_steps_n"]) == max(clevis_kit.flap_steps(s, 1)) and max(plan["stop_steps_n"]) == max(clevis_kit.stop_steps(s, 1))


def test_a_later_protocol_is_refused_when_a_printable_file_differs_from_the_issued_kit(tmp_path):
    new, old = tmp_path / "new", tmp_path / "old"
    for base in (new, old):
        for sub in ("3mf", "stl", "step"):
            (base / sub).mkdir(parents=True)
        (base / "stl/a.stl").write_bytes(b"solid")
        (base / "step/a.step").write_bytes(b"exported at " + base.name.encode())
    names = ["stl/a.stl", "step/a.step"]
    assert clevis_kit.geometry_changes(new, old, names) == []          # a STEP header carries its export time: not compared
    (new / "stl/a.stl").write_bytes(b"solid.")
    assert clevis_kit.geometry_changes(new, old, names) == ["stl/a.stl"]
    (old / "step/a.step").unlink()
    assert clevis_kit.geometry_changes(new, old, names) == names       # a file the issued kit does not have
    assert clevis_kit.geometry_changes(new, old, ["stl/gone.stl"]) == ["stl/gone.stl"]     # nor one that neither side has
    (old / "stl/only_issued.stl").write_bytes(b"solid")
    assert clevis_kit.geometry_changes(new, old, ["stl/only_issued.stl"]) == ["stl/only_issued.stl"]   # issued, no longer written
    # a 3MF plate is compared by content: the exporter stamps random object UUIDs and the archive carries timestamps
    import zipfile

    def plate(path, uuid, vertex, when):
        with zipfile.ZipFile(path, "w") as z:
            z.writestr(zipfile.ZipInfo("3D/3dmodel.model", date_time=when),
                       f'<object name="dil" id="1" p:UUID="{uuid}"><vertex x="{vertex}" y="0" z="0"/></object>')
            z.writestr(zipfile.ZipInfo("_rels/.rels", date_time=when), "<rels/>")
    plate(old / "3mf/b.3mf", "b32259b1-e7b0-4cf8-acc7-f957e194c6ff", "1.5", (2026, 11, 27, 19, 0, 18))
    plate(new / "3mf/b.3mf", "b57efb16-7bdd-412f-c7ad-e7434100f9c9", "1.5", (2026, 11, 27, 23, 8, 36))
    assert (old / "3mf/b.3mf").read_bytes() != (new / "3mf/b.3mf").read_bytes() and clevis_kit.geometry_changes(new, old, ["3mf/b.3mf"]) == []
    plate(new / "3mf/b.3mf", "b57efb16-7bdd-412f-c7ad-e7434100f9c9", "1.6", (2026, 11, 27, 23, 8, 36))     # one vertex moved by 0.1 mm
    assert clevis_kit.geometry_changes(new, old, ["3mf/b.3mf"]) == ["3mf/b.3mf"]
    (new / "3mf/b.3mf").write_bytes(b"not an archive")
    assert clevis_kit.geometry_changes(new, old, ["3mf/b.3mf"]) == ["3mf/b.3mf"]                             # unreadable: not the same


def test_fe_load_steps_list_every_step_of_the_plan_with_its_own_pin_and_keep_unsolved_steps_unsolved():
    plan = {"tension_steps_n": [20.0, 40.0], "tension_steps_metal_pin_n": [60.0, 80.0], "stop_steps_n": [1.0, 6.0], "flap_steps_n": [0.25, 1.0]}
    z = {"cheek_hole_pos": (6.0, 3.0, -5.0, 2.0)}

    def closed(*names):
        return {**{n: {"status_elements": {"sticking": 3, "sliding": 1}} for n in names}, "edge": {"status_elements": {"sticking": 0, "sliding": 0, "open_near": 9}}}

    def axial(f):
        return {"residual_force_ratio": 1e-6, "residual_moment_ratio": 1e-5, "reactions": {"pin_axial_restraint": {"force_n": [0.0, 0.1, f]}}}
    fe = {**FE_MAT2, "geometry": {**FE_GEO, "pin_diameter_mm": 5.0, "printed_pin_diameters_mm": [4.8]}, "runs": {
        # 1.5 % off the 1 N step: not that step (the tolerance is 1 % of the load, not a fixed 0.02 N)
        "pla480_stop_1p015": _fe_run2([1.015, 0.0, 0.0], z, pin=PLA48, pin_zone=(1.0, 0.5), tab=0.5),
        "pla480_pull40": _fe_run2([0.0, 40.0, 0.0], z, pin=PLA48, pin_zone=(5.0, 2.0), tab=0.45, contacts=closed("pin_tongue", "pin_cheek_pos"),
                                  equilibrium=axial(-0.7)),
        "pla480_flap0p25": _fe_run2([0.0, 0.0, 0.25], z, pin=PLA48, pin_zone=(1.0, 0.5), tab=0.60, contacts=closed("pin_tongue")),
        "pla480_flap1": _fe_run2([0.0, 0.0, 1.0], z, pin=PLA48, pin_zone=(3.0, 1.0), tab=1.50, contacts=closed("pin_tongue", "face_pos"),
                                 equilibrium=axial(1.9)),
        "pla480_stop242": _fe_run2([6.005, 0.0, 0.0], {"tail_root": (12.0, 1.0, -2.0, 3.0)}, pin=PLA48, pin_zone=(2.0, 1.0), tab=0.9),
        "flap1": _fe_run2([0.0, 0.0, 1.0], z, tab=2.53), "pull80": _fe_run2([0.0, 80.0, 0.0], z, tab=0.285),
        # a sensitivity run (friction 0.4) at the printed pin's diameter is not the base model: it is not paired with the printed run
        "steel480_flap1_mu04": _fe_run2([0.0, 0.0, 1.0], z, pin={**STEEL5, "diameter_mm": 4.8}, tab=9.9, friction=0.4),
        # a steel pin at the printed pin's diameter is not a hardware configuration: never a step's run
        "steel480_flap1": _fe_run2([0.0, 0.0, 1.0], z, pin={**STEEL5, "diameter_mm": 4.8}, tab=1.20)}}
    rows = clevis_kit.fe_load_steps(fe, 40.3, 2.0, plan)
    by = {(r["test"], r["load_n"], r["pin_type"]): r for r in rows}
    assert len(rows) == len(by) == 10                         # each step once; the metal pin's stop and pin-axis steps apart
    pull = by["çekme", 40.0, "basılı"]
    assert pull["arm_mm"] is None and pull["moment_nmm"] is None and pull["force_n"] == [0.0, 40.0, 0.0]      # collinear: no bending arm
    assert pull["closed_contacts"] == {"4.8": ["pin_cheek_pos", "pin_tongue"]} and pull["pin_axial_force_n"] == 0.7
    flap = by["pim ekseni", 1.0, "basılı"]
    assert (flap["run"], flap["arm_mm"], flap["moment_nmm"], flap["displacement_range_mm"]) == ("pla480_flap1", 40.3, 40.3, [1.5, 1.5])
    assert flap["closed_contacts"] == {"4.8": ["face_pos", "pin_tongue"]} and flap["pin_axial_force_n"] == 1.9
    assert by["pim ekseni", 0.25, "basılı"]["run"] == "pla480_flap0p25"
    metal = by["pim ekseni", 1.0, "metal"]                    # the steel-pin 2.53 mm belongs to the metal configuration only
    assert metal["run"] == "flap1" and metal["displacement_range_mm"] == [2.53, 2.53]
    stop = by["stop", 6.0, "basılı"]
    assert stop["run"] == "pla480_stop242" and stop["moment_nmm"] == pytest.approx(241.8) and stop["force_n"] == [6.0, 0.0, 0.0]
    # no run of their own: unsolved, with the missing pins named; another pin's result is not borrowed
    for key in (("çekme", 20.0, "basılı"), ("stop", 1.0, "basılı"), ("çekme", 60.0, "metal"), ("stop", 6.0, "metal")):
        assert by[key]["run"] is None and by[key]["utilisation_with_safety_factor"] is None, key
    assert by["stop", 1.0, "basılı"]["pins_missing_mm"] == [4.8] and by["stop", 6.0, "metal"]["pins_missing_mm"] == [5.0]
    # the pin's own flexibility at the same fit: the printed run beside the steel pin of the same diameter
    assert clevis_kit.fe_pin_material_effect(fe) == [{"force_n": [0.0, 0.0, 1.0], "pin_mm": 4.8, "printed_run": "pla480_flap1",
                                                      "steel_run": "steel480_flap1", "tab_printed_mm": 1.5, "tab_steel_mm": 1.2}]
    summary = clevis_kit.contact_summary({**fe, "geometry": {**fe["geometry"], "kit_sha256": "j"}}, "j", 40.3, 2.0, 1.0, "test", plan=plan)
    assert summary["steps"] == rows and summary["allowables_mpa"] == {"in_plane": 40.0, "across_layers": 20.0}
    assert "steps" not in clevis_kit.contact_summary({**fe, "geometry": {**fe["geometry"], "kit_sha256": "j"}}, "j", 40.3, 2.0, 1.0, "test")
    # a step of the plan above its declared value refuses the package, whichever list it is in (here the metal pin's pin-axis step)
    assert clevis_kit.fe_refusals(summary) == []
    fe["runs"]["flap1"]["stress"]["cheek_hole_pos"]["s_across_layers_max"][0] = 14.0                 # 2 x 14 / 20 > 1
    hot = clevis_kit.contact_summary({**fe, "geometry": {**fe["geometry"], "kit_sha256": "j"}}, "j", 40.3, 2.0, 1.0, "test", plan=plan)
    assert [c["step"] for c in clevis_kit.fe_refusals(hot)] == ["pim ekseni 1 N, metal pim"] and clevis_kit.contact_faults(hot, "j")
    both = {"checks": [{"step": "stop 6 N, basılı pim", "pin_type": "basılı", "force_n": [6.0, 0.0, 0.0], "utilisation_with_safety_factor": 1.2}],
            "steps": [{"step": "stop 6 N, basılı pim", "pin_type": "basılı", "force_n": [6.0, 0.0, 0.0], "utilisation_with_safety_factor": 1.2}]}
    assert len(clevis_kit.fe_refusals(both)) == 1                      # a step named in both lists is refused once
    # a run without its mesh or pin entry is skipped by the pin comparison, not a crash
    broken = {**fe, "runs": {**fe["runs"], "steel480_flap1": {k: v for k, v in fe["runs"]["steel480_flap1"].items() if k != "mesh"}}}
    assert clevis_kit.fe_pin_material_effect(broken) == [] and clevis_kit.fe_pin_material_effect({"runs": {"x": {}}}) == []


KIT3 = KIT2.with_name(KIT2.name + "_p2")
READY = ROOT / "reports/prototype_13in_20261118/ct4_test_readiness_20261127"


def test_updated_package_matches_the_code_keeps_the_issued_parts_and_gives_each_step_its_own_pin(ref):
    from pyfoldable.prototype import clevis_docs
    sums = lambda kit: dict(reversed(line.split("  ", 1)) for line in (kit / "SHA256SUMS").read_text(encoding="utf-8").splitlines())   # noqa: E731
    new, was = sums(KIT3), sums(KIT2)
    for name, h in new.items():
        assert hashlib.sha256((KIT3 / name).read_bytes()).hexdigest() == h, name
    s = _sel(ref)
    p = json.loads((KIT3 / "predictions.json").read_text(encoding="utf-8"))
    old = json.loads((KIT2 / "predictions.json").read_text(encoding="utf-8"))
    assert json.loads((KIT3 / "spec.json").read_text(encoding="utf-8")) == json.loads((KIT2 / "spec.json").read_text(encoding="utf-8"))
    assert p["protocol_revision"] == 2 and p["kit_design_sha256"] == clevis_kit.kit_identity(ref, s, 2) != old["kit_design_sha256"] == clevis_kit.kit_identity(ref, s)
    assert p["joint_sha256"] == old["joint_sha256"] == clevis.identity(ref, s) and p["issued_kit"]["kit_design_sha256"] == old["kit_design_sha256"]
    assert p["physical_qualification"] is False and p["operating_envelope"] is None and p["rpm_limit"] is None
    assert p["fold"] == old["fold"] and p["geometry"] == old["geometry"] and p["surface"] == old["surface"]      # the same specimen
    # the parts are the issued ones: every geometry file, byte for byte
    geo = sorted(n for n in new if n.split("/")[0] in clevis_kit.GEOMETRY_DIRS)
    assert geo == sorted(n for n in was if n.split("/")[0] in clevis_kit.GEOMETRY_DIRS) == p["issued_kit"]["geometry_files_identical"]
    assert len(geo) >= 10 and all(new[n] == was[n] for n in geo) and clevis_kit.geometry_changes(KIT3, KIT2, geo) == []
    # the plan: low steps added, the largest ones as issued
    tp, cs, plan = p["test_plan"], p["contact_solution"], clevis_kit.load_plan(s, 2)
    assert {k: tp[k] for k in plan} == plan and tp["stop_moment_at_max_nmm"] == old["test_plan"]["stop_moment_at_max_nmm"]
    assert tp["flap_moment_at_max_nmm"] == old["test_plan"]["flap_moment_at_max_nmm"]
    # model values: the second contact model's file, each body's layers on the axis the print transform gives
    fe = json.loads((READY / "fe_ct4" / "fe_cases.json").read_text(encoding="utf-8"))
    lever = p["geometry"]["tab_lever_mm"]
    frames = json.loads(json.dumps(clevis.print_layer_axes(s)))
    assert fe["geometry"]["print"] == frames == cs["print_frames"] and {k: v["axis"] for k, v in frames.items()} == {"clevis": 0, "tongue": 0, "pin": 2}
    counted = [r for r in fe["runs"].values() if clevis_kit.fe_run_ok(r)]
    assert len(counted) >= 10 and all(r["layer_axis"] == {"clevis": 0, "tongue": 0, "pin": 2} for r in counted)
    assert cs["checks"] == clevis_kit.fe_step_checks(fe, lever, tp["safety_factor"], flap_n=tp["flap_steps_n"][-1])
    assert cs["steps"] == clevis_kit.fe_load_steps(fe, lever, tp["safety_factor"], plan) and clevis_kit.fe_refusals(cs) == []
    assert cs["screening"] == clevis_kit.fe_directional_screening(fe, tp["safety_factor"]) and cs["screening"]["rpm_screening"] > 0
    assert cs["pin_material_effect"] == clevis_kit.fe_pin_material_effect(fe)
    # the largest step of every test is solved with all three printed pins of the kit, and the metal pull with the metal pin
    for c in cs["checks"]:
        assert c["run"] and c["pins_missing_mm"] == [] and c["utilisation_with_safety_factor"] <= 1.0, c["step"]
        assert c["pins_solved_mm"] == ([5.0] if c["pin_type"] == "metal" else [4.7, 4.8, 4.9]), c["step"]
    # a step without a run of its own is unsolved in the package; it is not filled from another pin
    by = {(c["test"], c["load_n"], c["pin_type"]): c for c in cs["steps"]}
    assert len(by) == len(cs["steps"]) == 2 + 2 + len(plan["flap_steps_n"]) + len(plan["stop_steps_n"]) + 2
    for c in cs["steps"]:
        if c["run"] is not None:
            assert fe["runs"][c["run"]]["pin"]["material"] == {"basılı": "pla", "metal": "steel"}[c["pin_type"]], c["step"]
    # documents: the code's own text for this package
    proto = (KIT3 / "DENEME_PROTOKOLU.md").read_text(encoding="utf-8")
    form = (KIT3 / "BASKI_VE_DENEME_KAYDI.md").read_text(encoding="utf-8")
    start = (KIT3 / "00_ONCE_BENI_OKU.md").read_text(encoding="utf-8")
    assert proto == clevis_docs.protocol2(ref, s, p) and form == clevis_docs.form2(ref, s, p) and start == clevis_docs.start(ref, s, p)
    assert "Geometri değişmedi" in start and "bayt bayt" in start and "yeniden basmak gerekmez" in start and "dilimlenmedi" in start
    for text in ("kuvvete dik", "`readings`", "`off_axis_deg`", "pim başı üstte", "firar kenarı aşağıda", "Durma koşulları", "bu protokolde yoktur",
                 "metal pimli çözüm basılı pimli", "kendi ağırlığıyla dururken", "Varsayım H1", "Varsayım H4", "modellenmedi", "garanti edilmez",
                 "rotoru doğrulamaz", "pimin sonucudur", "bu deneme referans yüke ulaşmaz", "koruyucu gözlük", "Kanca ve ipin kütlesini tartın"):
        assert text in proto, text
    assert "Okuma sayfası: 3c" in form and "boşaltma" in form and "Kol [mm]" in form and "Klips yerinde mi" in form
    fx = p["fixture"]
    assert 3.0 < fx["tongue_part_mass_g"] < 6.0 and 0.0 < fx["own_weight_as_tab_force_n"] < 0.05 and fx["tests"]["stop"]["gravity_hinge"] == [1.0, 0.0, 0.0]
    # the blank record is this package's, and a record follows its own protocol: the same hardware, judged by moment
    tpl = json.loads((KIT3 / "deneme_kaydi.json").read_text(encoding="utf-8"))
    assert tpl["schema"] == clevis_kit.SCHEMA and tpl["kit_design_sha256"] == p["kit_design_sha256"] and tpl["load_trials"] == []
    pin = {"pin_nominal_mm": 4.8, "pin_measured_mm": 4.82, "residual_mm": None}
    stop = lambda **kw: _trial(**{"test": "stop", "force": 6.0, "stop_held": True, **pin, **kw})   # noqa: E731
    axis = lambda **kw: _trial(**{"test": "pim ekseni", "force": 1.0, **pin, **kw})                # noqa: E731
    out = clevis_kit.classify(clevis_kit.parse(_record2(p, [stop(lever_mm=lever), stop(lever_mm=100.0), axis(lever_mm=lever), axis(lever_mm=60.0)],
                                                      pin_variant_mm=4.8, pin_diameter_a_mm=4.82), p), p)
    # CT4's own budgets (242 and 40.3 N.mm): 1 N along the pin at 60 mm is inside the plates kit's 2 N budget, not inside this one
    assert [r["Durum"] for r in out["trials"]] == ["uyarı yok", "moment sınırı aşıldı", "uyarı yok", "moment sınırı aşıldı"]
    with pytest.raises(clevis_kit.fit.RecordError):                    # a record written for the kit as first issued stays with that kit
        clevis_kit.parse(_record2(old, [], pin_variant_mm=4.8, pin_diameter_a_mm=4.82), p)


def test_a_later_protocol_is_never_written_into_the_issued_folder(ref):
    s = _sel(ref)
    for target in (KIT2, KIT2 / "yeni" / "paket"):
        with pytest.raises(ValueError, match="Yayımlanan paketin klasörüne yazılmaz"):
            clevis_kit.export_package(ref, s, target, issued=KIT2)         # refused before anything is built or written
    assert not (KIT2 / "yeni").exists()


def test_the_tools_that_made_the_issued_kits_refuse_to_regenerate_them():
    import subprocess
    import sys
    base = ROOT / "reports/prototype_13in_20261118"
    sums = lambda: [(base / k / "SHA256SUMS").read_bytes() for k in ("CT1_clevis_specimen", "CT4_clevis_specimen")]   # noqa: E731
    before = sums()
    for tool, args in (("clevis_development_20261126/tools/make_kit.py", []), ("clevis_surface_strength_20261127/tools/make_kit.py", ["CT1"]),
                       ("clevis_surface_strength_20261127/tools/make_kit.py", ["CT4"])):
        r = subprocess.run([sys.executable, str(base / tool), *args], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode != 0 and "not regenerated" in r.stderr, (tool, args, r.stderr[-300:])
    assert sums() == before and not list(base.glob("*_clevis_specimen.new"))
