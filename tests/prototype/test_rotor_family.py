"""Dimensional contract of the full-rotor families, the parent blade and the solid-free screening."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from pyfoldable.prototype import clevis, rotor_family as rf
from pyfoldable.prototype import design as pd

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen"


@pytest.fixture(scope="module")
def ct4():
    return clevis.ClevisSpec(**json.loads((KIT / "spec.json").read_text(encoding="utf-8"))["clevis"])


def test_thirteen_inches_is_a_different_dimension_in_each_family():
    a = rf.dimensions("A", hub_radius_mm=15.0, hinge_radius_mm=99.0)
    b = rf.dimensions("B", hub_radius_mm=30.0, hinge_radius_mm=198.0)
    c = rf.dimensions("C", hub_radius_mm=20.0, outer_length_mm=110.0)
    assert (a.diameter_mm, a.tip_radius_mm) == (330.2, 165.1)             # 13 in is the diameter
    assert (b.diameter_mm, b.tip_radius_mm) == (660.4, 330.2)             # 13 in is the radius
    assert (c.hinge_radius_mm, c.tip_radius_mm, c.diameter_mm) == (165.1, 275.1, 550.2)     # 13 in is the fixed rotor
    assert (a.fixed_span_mm, a.outer_span_mm) == (84.0, pytest.approx(66.1))                # spans exclude the hub
    # D: the same words give two rotors, 2 x b apart in diameter; the origin is never assumed
    shaft = rf.dimensions("D", hub_radius_mm=30.0, outer_length_mm=100.0, length_origin="shaft")
    edge = rf.dimensions("D", hub_radius_mm=30.0, outer_length_mm=100.0, length_origin="hub_edge")
    assert (shaft.hinge_radius_mm, edge.hinge_radius_mm) == (330.2, 360.2) and edge.diameter_mm - shaft.diameter_mm == pytest.approx(60.0)
    assert shaft.fixed_span_mm == pytest.approx(300.2) and edge.fixed_span_mm == pytest.approx(330.2)
    with pytest.raises(rf.DimensionError, match="nereden ölçüldüğü"):
        rf.dimensions("D", hub_radius_mm=30.0, outer_length_mm=100.0)


@pytest.mark.parametrize("family, kw", [
    ("A", dict(outer_length_mm=60.0)), ("A", dict(hinge_radius_mm=99.0, outer_length_mm=66.1)), ("A", dict()),
    ("B", dict(outer_length_mm=100.0)), ("C", dict(hinge_radius_mm=165.1)), ("C", dict()),
    ("A", dict(hinge_radius_mm=99.0, length_origin="hub_edge")), ("C", dict(outer_length_mm=50.0, length_origin="hub_edge")),
    ("A", dict(hinge_radius_mm=200.0)), ("A", dict(hinge_radius_mm=10.0)), ("A", dict(hinge_radius_mm=float("nan"))),
    ("B", dict(hinge_radius_mm=True)), ("C", dict(outer_length_mm=-5.0)), ("E", dict(hinge_radius_mm=99.0)),
    ("D", dict(outer_length_mm=50.0, length_origin="tip"))])
def test_a_wrong_free_dimension_or_an_impossible_rotor_is_refused(family, kw):
    with pytest.raises(rf.DimensionError):
        rf.dimensions(family, hub_radius_mm=15.0, **kw)


def test_search_grids_cover_the_stated_fractions_and_keep_each_familys_fixed_length():
    for family, origin in (("A", None), ("B", None), ("C", None), ("D", "shaft"), ("D", "hub_edge")):
        grid = rf.search_grid(family, origin)
        assert [round(g.hinge_radius_mm / g.tip_radius_mm, 6) for g in grid] == list(rf.HINGE_FRACTIONS)
        assert all(g.hub_radius_mm == pytest.approx(15.0 * g.scale) for g in grid)       # the template's hub ratio
    assert {g.tip_radius_mm for g in rf.search_grid("A")} == {165.1} and {g.tip_radius_mm for g in rf.search_grid("B")} == {330.2}
    assert {g.hinge_radius_mm for g in rf.search_grid("C")} == {165.1} and {g.hinge_radius_mm for g in rf.search_grid("D", "shaft")} == {330.2}
    assert all(g.fixed_span_mm == pytest.approx(330.2) for g in rf.search_grid("D", "hub_edge"))     # 13 in outside the hub


def test_parent_is_the_template_scaled_alike_and_the_issued_reference_at_scale_one(ct4):
    ref = clevis.reference_design(ROOT)
    a = rf.dimensions("A", hub_radius_mm=15.0, hinge_radius_mm=99.0)
    d = rf.parent_design(ROOT, a)
    assert d.planform == ref.planform and d.print_model == ref.print_model and d.hub_radius_mm == ref.hub_radius_mm
    assert clevis.identity(d, ct4) == clevis.identity(ref, ct4)             # family A at h = 99 is the issued CT4 joint
    b = rf.dimensions("B", hub_radius_mm=30.0, hinge_radius_mm=198.0)
    big = rf.parent_design(ROOT, b)
    assert big.planform.diameter_mm == 660.4 and big.print_model.min_te_thickness_mm == pytest.approx(1.6) and big.hub_radius_mm == 30.0
    for (r0, c0, t0), (r1, c1, t1) in zip(ref.planform.stations, big.planform.stations):
        assert (r1, c1, t1) == (pytest.approx(2 * r0), pytest.approx(2 * c0), pytest.approx(t0))
    # similar sections: the same normalised coordinates, which is what lets one polar record serve both
    from pyfoldable.core.airfoil import airfoil_coordinate_sha256
    from pyfoldable.prototype import aero
    assert airfoil_coordinate_sha256(aero.section_airfoil(big, 60.0)) == airfoil_coordinate_sha256(aero.section_airfoil(ref, 30.0))
    assert airfoil_coordinate_sha256(aero.section_airfoil(big, 30.0)) != airfoil_coordinate_sha256(aero.section_airfoil(ref, 30.0))


def test_joint_variants_keep_or_scale_exactly_what_they_say_and_are_new_identities(ct4):
    b = rf.dimensions("B", hub_radius_mm=30.0, hinge_radius_mm=198.0)
    d = rf.parent_design(ROOT, b)
    same, interface, scaled = (rf.joint_spec(ct4, b, h) for h in rf.HARDWARE)
    assert replace(same, name=ct4.name, hinge_radius_mm=ct4.hinge_radius_mm) == ct4
    kept = ("pin_diameter_mm", "hole_clearance_mm", "tongue_mm", "cheek_mm", "axial_gap_mm", "radial_gap_mm", "face_gap_mm")
    assert all(getattr(interface, k) == getattr(ct4, k) for k in kept) and interface.lap_radius_mm == 2 * ct4.lap_radius_mm
    assert interface.thickness_mm == ct4.thickness_mm and scaled.pin_diameter_mm == 10.0 and scaled.tongue_mm == 4.8
    assert all(getattr(scaled, k) == getattr(ct4, k) for k in ("axial_gap_mm", "radial_gap_mm", "face_gap_mm", "hole_clearance_mm"))
    ids = {rf.identity(d, s, b) for s in (same, interface, scaled)}
    assert len(ids) == 3 and clevis.identity(clevis.reference_design(ROOT), ct4) not in {clevis.identity(d, s) for s in (same, interface, scaled)}
    with pytest.raises(rf.DimensionError):
        rf.joint_spec(ct4, b, "bigger")


def test_screening_recomputes_loads_for_the_candidate_and_keeps_excluded_candidates_with_their_reasons(ct4):
    a = rf.dimensions("A", hub_radius_mm=15.0, hinge_radius_mm=99.0)
    d = rf.parent_design(ROOT, a)
    row = rf.screen(d, rf.joint_spec(ct4, a, "ct4"), a, 6000.0)
    # the issued CT4 at its reference case, from blade sections alone: the knuckle's own mass is not in a strip value
    # (the solids give 4.46 g and 207 N), which is why finalists are rebuilt as solids
    assert row["outer_mass_g"] == pytest.approx(3.48, abs=0.05) and row["cf_force_n"] == pytest.approx(168.5, rel=0.01)
    assert row["max_thickness_ratio"] == pytest.approx(0.246, abs=0.005) and row["reasons"] == [] and row["travel_deg"] > 80.0
    assert row["bearing_tongue_mpa"] == pytest.approx(row["cf_force_n"] / (5.0 * 2.4))
    # the same joint moved into the 26-inch blade does not fold: the lap disc is smaller than the distance to the edge
    b = rf.dimensions("B", hub_radius_mm=30.0, hinge_radius_mm=198.0)
    big = rf.parent_design(ROOT, b)
    stuck = rf.screen(big, rf.joint_spec(ct4, b, "ct4"), b, 1500.0)
    assert any("katlanma yok" in r for r in stuck["reasons"]) and stuck["travel_deg"] == 0.0 and stuck["cf_force_n"] > 0
    # with the planar dimensions scaled it folds, and the issued 6.5 mm knuckle fits the 12 % section without thickening
    fits = rf.screen(big, rf.joint_spec(ct4, b, "interface"), b, 1500.0)
    assert fits["travel_deg"] > 80.0 and fits["max_thickness_ratio"] < 0.14 and fits["smooth_deviation_mm"] < 0.35
    # loads follow the candidate's own mass and speed: 8 x the mass, twice the radius, 1/16 of the speed squared
    assert fits["outer_mass_g"] == pytest.approx(8 * row["outer_mass_g"], rel=0.02)
    assert fits["cf_force_n"] == pytest.approx(row["cf_force_n"] * 8 * 2 / 16, rel=0.03)
    # a hinge too far out leaves no room for the lap disc: refused with the reason, never silently dropped
    out = rf.dimensions("A", hub_radius_mm=15.0, hinge_radius_mm=150.0)
    assert rf.screen(d, rf.joint_spec(ct4, out, "ct4"), out, 6000.0)["reasons"]
    assert rf.identity(d, rf.joint_spec(ct4, a, "ct4"), a) != rf.identity(big, rf.joint_spec(ct4, b, "interface"), b)


def test_a_candidate_is_taken_from_the_grid_only_and_family_d_never_without_its_origin(ct4):
    dims, d, spec = rf.candidate(ROOT, ct4, "B", 0.70, "interface")
    assert spec.name == "B-h231-interface" and dims.hinge_radius_mm == pytest.approx(231.14) and d.planform.diameter_mm == 660.4
    assert (spec.pin_diameter_mm, spec.tongue_mm, spec.cheek_mm, spec.thickness_mm) == (ct4.pin_diameter_mm, ct4.tongue_mm, ct4.cheek_mm, ct4.thickness_mm)
    for family, x, origin in (("B", 0.72, None), ("D", 0.70, None), ("A", 0.70, "hub_edge")):
        with pytest.raises(rf.DimensionError):
            rf.candidate(ROOT, ct4, family, x, "interface", origin)


def test_the_stored_study_keeps_every_candidate_and_no_vendor_table():
    study = json.loads((ROOT / "reports/prototype_13in_20261118/full_rotor_20261202/families.json").read_text(encoding="utf-8"))
    assert study["physical_qualification"] is False and study["baseline"]["joint_identity_reproduced"] is True
    cands = study["candidates"]
    assert len(cands) == 5 * len(rf.HINGE_FRACTIONS) * len(rf.HARDWARE) and len({c["identity"] for c in cands}) == len(cands)
    # an excluded candidate stays with its reasons; one without a speed has no load at all (never a zero)
    assert all(isinstance(c["reasons"], list) for c in cands) and any(c["reasons"] for c in cands)
    blind = [c for c in cands if c.get("reasons_load")]
    assert blind and all(not set(rf.LOAD_KEYS) & set(c) and c["rpm"] is None for c in blind)
    # ... and is not called unseated for want of a speed: seating is a sign, and its lever M/P is kept
    assert any(not c["reasons"] for c in blind) and all(c.get("seating_lever_mm") == c.get("seating_lever_mm") for c in blind)
    assert len({c["candidate"] for c in cands}) == len(cands)             # the name identifies the candidate in every family
    # the owner's PE0 file: ratios rounded for the design argument only, no station table, no radii or chords
    src = study["source_summary"]
    assert src["sha256"].startswith("2972e1b9") and src["stations"] == 51
    assert set(src) == {"sha256", "version", "simulation_date", "stations", "airfoil_declarations", "importer", "over_hinge_fractions", "note"}
    assert all(isinstance(a, str) for a in src["airfoil_declarations"])
    assert all(not isinstance(v, list) or len(v) == 2 for v in src["over_hinge_fractions"].values())    # bands, never per-station values


def test_outer_aero_resultant_keeps_each_force_at_its_own_place_and_the_pitching_moment():
    """Thrust and drag centroids differ, the aerodynamic centre is off the pin's chord line and the section has a
    pitching moment: lumping both forces at the thrust radius on the span line loses all three."""
    import numpy as np

    from pyfoldable.prototype import aero
    d = clevis.reference_design(ROOT)

    class Polars:                                           # only what the resultant asks of a schedule
        def section(self, x):
            return self

        def query(self, **kw):
            return type("Q", (), {"cm": -0.1})()
    rows = [{"r_mm": 110.0, "width_mm": 10.0, "alpha_deg": 4.0, "reynolds": 80e3, "mach": 0.2, "dT_dr_n_per_m": 40.0, "dQ_dr_nm_per_m": 0.5},
            {"r_mm": 150.0, "width_mm": 10.0, "alpha_deg": 3.0, "reynolds": 60e3, "mach": 0.3, "dT_dr_n_per_m": 20.0, "dQ_dr_nm_per_m": 0.9},
            {"r_mm": 60.0, "width_mm": 10.0, "alpha_deg": 5.0, "reynolds": 90e3, "mach": 0.1, "dT_dr_n_per_m": 99.0, "dQ_dr_nm_per_m": 9.0}]
    P = np.array([6.0, 99.0, 0.4])
    got = rf.outer_aero_resultant(d, Polars(), {"elements": rows}, P, 100.0)
    f = [np.array([r["dQ_dr_nm_per_m"] / (r["r_mm"] / 1000.0) * 0.01 / 2, 0.0, r["dT_dr_n_per_m"] * 0.01 / 2]) for r in rows[:2]]
    rho, mu = aero.ATMOSPHERE["air_density_kg_m3"], aero.ATMOSPHERE["dynamic_viscosity_pa_s"]
    pitch = [-0.1 * 0.5 * (r["reynolds"] * mu) ** 2 / rho * 0.01 * 1000.0 for r in rows[:2]]
    M = sum(np.cross(np.array([0.0, r["r_mm"], 0.0]) - P, fi) + np.array([0.0, p, 0.0]) for r, fi, p in zip(rows, f, pitch))
    assert got["annuli"] == 2 and got["force_n"] == pytest.approx(list(f[0] + f[1]))      # the inboard annulus is not the outer blade's
    assert got["moment_about_point_nmm"] == pytest.approx(list(M))
    assert got["pitching_moment_nmm"] == pytest.approx(sum(pitch)) and got["pitching_moment_nmm"] < 0     # nose-down
    assert got["drag_radius_mm"] > got["thrust_radius_mm"]
    lumped = np.cross(np.array([0.0, got["thrust_radius_mm"], P[2]]) - P, np.array(got["force_n"]))
    assert abs(lumped[2] - M[2]) > 1e-3 and abs(lumped[1] - M[1]) > 1e-3                    # what the lumped call dropped
