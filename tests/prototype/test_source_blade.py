"""A blade rebuilt from a PE0 station table: sections, placement, scaling and what stays untouched.

The table below is a first-party synthetic file (not a vendor's); the two sections are project catalog profiles."""
import math
from pathlib import Path

import numpy as np
import pytest

from pyfoldable.core.apc_pe0 import parse_apc_pe0
from pyfoldable.core.profile_catalog import load_project_airfoil
from pyfoldable.prototype import cad, clevis, source_blade as sb
from pyfoldable.prototype.design import from_json, to_json

ROOT = Path(__file__).resolve().parents[2]
IN = 25.4
# station chord pitch x3 sweep rake thickness twist max-thick area zhigh cgy cgz  [in, deg]
PE0 = b"""12x6 synthetic
v-test-1
Simulation Date: 02/24/2026
 1.0000 1.0000 6.0 6.0 6.0 0.4000 0.3000 0.1500 30.0 0.1500 0.1000 0.0 0.0 0.0
 2.0000 1.2000 6.0 6.0 6.0 0.4500 0.2500 0.1000 20.0 0.1200 0.0900 0.0 0.0 0.0
 3.0000 1.1000 6.0 6.0 6.0 0.4000 0.2000 0.0900 15.0 0.0990 0.0700 0.0 0.0 0.0
 4.0000 0.9000 6.0 6.0 6.0 0.3000 0.1200 0.0800 12.0 0.0720 0.0450 0.0 0.0 0.0
 5.0000 0.6000 6.0 6.0 6.0 0.1500 0.0500 0.0800 10.0 0.0480 0.0200 0.0 0.0 0.0
 5.8000 0.3500 6.0 6.0 6.0 0.0200 0.0000 0.0800 9.0 0.0280 0.0070 0.0 0.0 0.0
 6.0000 0.0200 6.0 6.0 6.0 -0.3000 -0.0500 0.0800 8.9 0.0016 0.0000 0.0 0.0 0.0
 RADIUS: 6.00
 HUBRAD: 0.30
 HUBTRA: 1.00
 BLADES: 2
 AIRFOIL1: 3.00, NACA2412
 AIRFOIL2: 5.00, NACA4412
"""


@pytest.fixture(scope="module")
def source():
    geo = parse_apc_pe0(PE0, source_url="first-party synthetic table")
    return geo, load_project_airfoil("NACA2412"), load_project_airfoil("NACA4412")


def test_section_has_the_table_thickness_and_an_unscaled_camber_line(source):
    _, first, second = source
    x, camber_first, _ = sb.thickness_form(first.coordinates)
    _, camber_second, _ = sb.thickness_form(second.coordinates)
    for blend, camber in ((0.0, camber_first), (1.0, camber_second), (0.5, 0.5 * (camber_first + camber_second))):
        prof = sb.section_profile(first, second, blend, 0.08)
        _, c, t = sb.thickness_form(prof)
        assert t.max() == pytest.approx(0.08, abs=1e-9)           # the table's ratio, whatever the section's own was
        assert np.abs(c - camber).max() < 1e-9                    # thinning a section does not flatten its camber
    assert prof[0, 0] == 1.0 and prof[sb.N_SIDE - 1, 0] == 0.0 and len(prof) == 2 * sb.N_SIDE - 1


def test_coordinate_tables_are_resampled_through_a_smooth_contour(source):
    """Straight lines between a table's points facet the leading edge; the spline keeps the tabulated points and
    rounds between them."""
    from pyfoldable.visualization.blade_surface import resample_profile
    _, first, _ = source
    raw = np.asarray(first.coordinates)
    smooth, linear = sb.smooth_profile(raw), resample_profile(raw, sb.N_SIDE)
    assert smooth.shape == linear.shape and np.allclose(smooth[:, 0], linear[:, 0], atol=1e-12)
    assert smooth[0] == pytest.approx(raw[0]) and smooth[-1] == pytest.approx(raw[-1])      # the table's datum points are kept exactly
    assert tuple(smooth[sb.N_SIDE - 1]) == tuple(raw[np.argmin(raw[:, 0])])
    d = np.abs(smooth[:, 1] - linear[:, 1])
    assert 1e-4 < d.max() < 1e-2                                    # straight lines cut up to 0.4 % of the chord off the nose
    nose = smooth[:, 0] < 0.02
    assert d[nose].max() == d.max() or d[nose].max() > 0.3 * d.max()        # and mostly at the nose
    x, c1, t1 = sb.thickness_form(smooth)                           # a section already on the stations is not resampled again
    assert np.array_equal(x, smooth[:sb.N_SIDE, 0]) and t1.max() == pytest.approx(0.12, abs=2e-3)


def test_blend_runs_between_the_declared_transition_radii_only(source):
    geo, _, _ = source
    assert [sb.blend_at(geo, r * IN / 1000.0) for r in (1.0, 3.0, 4.0, 5.0, 5.9)] == pytest.approx([0.0, 0.0, 0.5, 1.0, 1.0])


def test_planform_keeps_chord_twist_and_the_leading_edge_datum(source):
    geo, first, second = source
    plan = sb.planform(geo, first, second)
    assert plan.diameter_mm == pytest.approx(2 * 6.0 * IN)        # its own size: the last station is the tip
    assert plan.stations[0] == pytest.approx((1.0 * IN, 1.0 * IN, 30.0))      # starts at the hub transition
    assert plan.stations[-1][0] == pytest.approx(0.98 * 6.0 * IN)             # ends at 0.98 R, interpolated
    assert plan.stations[-1][1] == pytest.approx((0.35 + 0.4 * (0.02 - 0.35)) * IN)
    d = sb.design(geo, first, second)
    r = 3.0 * IN
    sec = cad.section_points(d, r)
    le, te = sec[sb.N_SIDE - 1], 0.5 * (sec[0] + sec[-1])
    assert le[[0, 2]] == pytest.approx([-0.40 * IN, 0.20 * IN], abs=1e-6)     # x = −SWEEP (toward the leading edge), z = RAKE
    assert np.linalg.norm((te - le)[[0, 2]]) == pytest.approx(1.1 * IN, rel=2e-3)   # the printable ramp is symmetric
    assert math.degrees(math.atan2(le[2] - te[2], te[0] - le[0])) == pytest.approx(15.0, abs=0.05)   # trailing edge lower


def test_scaling_to_another_diameter_keeps_twist_and_normalised_sections(source):
    geo, first, second = source
    small, big = sb.planform(geo, first, second), sb.planform(geo, first, second, diameter_mm=2 * 2 * 6.0 * IN)
    for a, b in zip(small.stations, big.stations):
        assert b == pytest.approx((2 * a[0], 2 * a[1], a[2]))
    for a, b in zip(small.sections, big.sections):
        assert (b[0], b[1], b[2]) == pytest.approx((2 * a[0], 2 * a[1], 2 * a[2]))
        assert a[3] == b[3]


def test_print_rule_is_absolute_so_a_small_blade_changes_more(source):
    geo, first, second = source
    rule = sb.PrintRule()
    asis, small, big = (sb.design(geo, first, second, diameter_mm=D, printable=p)
                        for D, p in ((None, None), (None, rule), (4 * 2 * 6.0 * IN, rule)))
    assert small.print_model.min_te_thickness_mm == 0.0 and rule.tag in small.planform.profile_id      # the rule is in the sections
    r, chord = 0.98 * 6.0 * IN, (0.35 + 0.4 * (0.02 - 0.35)) * IN                    # 5.5 mm chord at 8 %: 0.44 mm thick
    t = lambda d, k=1.0: sb.thickness_ratio(d, k * r) * d.section(k * r)[0]          # noqa: E731
    te = lambda d, k=1.0: (lambda p: (p[0, 1] - p[-1, 1]) * d.section(k * r)[0])(cad.printable_profile(d, 1.0, radius_mm=k * r))   # noqa: E731
    assert t(asis) == pytest.approx(0.08 * chord, rel=1e-6)
    assert t(small) == pytest.approx(rule.min_thickness_mm, rel=1e-6)                # thickened to the floor
    assert te(small) == pytest.approx(rule.te_fraction * rule.min_thickness_mm, rel=1e-6)   # edge capped by the thickness
    assert t(big, 4.0) == pytest.approx(0.08 * 4 * chord, rel=1e-6)                  # four times the size: the floor does not bite
    assert te(big, 4.0) == pytest.approx(rule.te_fraction * 0.08 * 4 * chord, rel=1e-6)
    mid = 3.0 * IN                                                                    # 27.9 mm chord, 9 %: only the edge changes
    assert sb.thickness_ratio(small, mid) == pytest.approx(0.09, rel=1e-6)
    edge = cad.printable_profile(small, 1.0, radius_mm=mid)
    assert (edge[0, 1] - edge[-1, 1]) * 1.1 * IN == pytest.approx(rule.te_mm, rel=1e-6)
    _, camber, _ = sb.thickness_form(cad.base_profile(asis, radius_mm=mid))
    assert np.abs(sb.thickness_form(edge)[1] - camber).max() < 1e-9                  # the camber line is not touched


def test_a_sectioned_blade_refuses_a_profile_named_by_chord_alone(source):
    d = sb.design(*source)
    with pytest.raises(ValueError, match="radius"):
        cad.printable_profile(d, 25.0)
    assert len(cad.printable_profile(d, 25.0, radius_mm=60.0)) == 2 * sb.N_SIDE - 1


def test_reconstruction_check_measures_the_file_columns(source):
    geo, first, second = source
    check = sb.reconstruction_check(geo, first, second)
    assert check["stations"] == 6                                 # the interpolated end station has no check columns
    assert abs(check["zones"]["first_section"]["max_thickness_error_mm"]["max"]) < 1e-6
    assert check["zones"]["blend"]["area_ratio"]["stations"] == 1
    first_row = check["rows"][0]
    assert first_row["zhigh_error_camber_scaled_mm"] != pytest.approx(first_row["zhigh_error_mm"])
    # the section centroid against the file's mass offsets is what tells the sign of SWEEP: a table whose CGY is the
    # centroid of the section as stacked here agrees with this reading and disagrees with the reversed one
    row = check["rows"][2]                                         # r = 3 in: sweep 0.40 in, chord 1.1 in, twist 15 deg
    stacked_cg = row["cg_fore_aft_error_mm"] + 0.0                 # the synthetic file's CGY is 0 there
    assert stacked_cg == pytest.approx(0.40 * IN - 0.42 * 1.1 * IN, abs=0.6)       # leading edge 0.40 in ahead, centroid near 42 % chord
    assert row["cg_fore_aft_error_if_sweep_reversed_mm"] == pytest.approx(-stacked_cg)
    assert set(check["zones"]["first_section"]) >= {"cg_fore_aft_error_mm", "cg_fore_aft_error_if_sweep_reversed_mm", "cg_elevation_error_mm"}


def test_template_design_files_keep_their_bytes(source):
    """The new planform field is not written for a blade that does not use it: a regenerated issued kit has the same files."""
    text = to_json(clevis.reference_design(ROOT))
    assert '"sections"' not in text and from_json(text) == clevis.reference_design(ROOT)
    assert '"sections"' in to_json(sb.design(*source))


def test_design_round_trips_through_json_with_its_sections(source):
    d = sb.design(*source)
    again = from_json(to_json(d))
    assert again.planform == d.planform and again.identity == d.identity


def test_template_blades_are_unchanged_by_the_new_field():
    ref = clevis.reference_design(ROOT)
    assert ref.planform.sections == ()
    assert cad.stacking(ref, 99.0) == (0.25, 0.0, 0.0) and cad.quarter_chord(ref, 99.0) == (0.0, 0.0)
    spec = clevis.ClevisSpec()
    assert clevis.frame(ref, spec)["P"][0] == spec.pin_x_mm       # still from the pitch axis


def test_joint_frame_follows_the_swept_quarter_chord(source):
    d = sb.design(*source, diameter_mm=2 * 2 * 6.0 * IN)          # twice the size
    spec = clevis.ClevisSpec(hinge_radius_mm=2 * 4.0 * IN, pin_x_mm=3.0, skin="blended")
    fr = clevis.frame(d, spec)
    qx, _ = cad.quarter_chord(d, spec.hinge_radius_mm)
    assert fr["P"][0] == pytest.approx(qx + 3.0)
    assert fr["to_le_mm"] + fr["to_te_mm"] == pytest.approx(fr["chord_mm"], rel=0.02)


def test_blade_normal_pin_follows_the_raked_mid_surface_and_needs_less_thickening(source):
    """The synthetic blade's leading edge drops 2 mm over an inch of span around the hinge: a flat knuckle on a pin
    that ignores that slope needs a thicker section than one on a pin normal to the blade."""
    d = sb.design(*source, diameter_mm=2 * 2 * 6.0 * IN)
    flat = clevis.ClevisSpec(hinge_radius_mm=2 * 4.0 * IN, pin_x_mm=3.0, skin="blended", lap_radius_mm=22.0, tab_radius_mm=9.0)
    tilted = clevis.with_spec(flat, axis="blade_normal")
    assert clevis.validate(d, tilted) == []
    a, b = clevis.frame(d, flat), clevis.frame(d, tilted)
    assert np.allclose(a["P"], b["P"]) and np.allclose(a["e1"], b["e1"])          # the same pin point and chord direction
    assert abs(b["n"] @ b["e1"]) < 1e-12 and abs(b["n"] @ b["e2"]) < 1e-12 and np.linalg.norm(b["n"]) == pytest.approx(1.0)
    slope = math.degrees(math.asin(-b["e2"][2]))
    assert 1.0 < abs(slope) < 8.0 and a["e2"][2] == 0.0                           # the span axis follows the blade, by a few degrees
    need = lambda s: max(k for _, k in clevis.zone_scale(d, s)[1])                # noqa: E731
    assert need(tilted) < 0.97 * need(flat)
    ref = clevis.reference_design(ROOT)                                           # a blade without rake: nearly the same frame
    r0, r1 = (clevis.frame(ref, clevis.ClevisSpec(axis=ax)) for ax in ("chord_normal", "blade_normal"))
    assert np.degrees(np.arccos(np.clip(r0["n"] @ r1["n"], -1, 1))) < 1.5


def test_similar_blades_share_polar_families_and_a_missing_one_is_an_error(source):
    from pyfoldable.core.models import PolarTable
    from pyfoldable.core.polar import PolarFamily
    geo, first, second = source
    a, b = sb.design(geo, first, second), sb.design(geo, first, second, diameter_mm=2.37 * 2 * 6.0 * IN)
    r = 4.0 * IN
    table = PolarTable("x", 1e5, 0.0, (0.0, 0.1), (0.1, 0.2), (0.01, 0.01), (0.0, 0.0), "test")
    stored = [(np.array(sb.section_airfoil(a, r).coordinates), PolarFamily((table,)))]
    assert sb.family_for(b, 2.37 * r, 1.0, stored) is stored[0][1]           # the scaled blade's section is the same shape
    assert sb.thickness_ratio(a, r, 1.5) == pytest.approx(1.5 * sb.thickness_ratio(a, r), rel=1e-6)
    with pytest.raises(KeyError, match="No polar family"):
        sb.family_for(a, r, 1.5, stored)                                      # the thickened section is another section
    with pytest.raises(KeyError, match="No polar family"):
        sb.schedule(a, [(r, 1.0), (5.0 * IN, 1.0)], stored, "partial")


def test_zone_anchors_follow_the_blended_joint(source):
    d = sb.design(*source, diameter_mm=2 * 2 * 6.0 * IN)
    spec = clevis.ClevisSpec(hinge_radius_mm=2 * 4.0 * IN, pin_x_mm=3.0, skin="blended")
    anchors = sb.zone_anchors(d, spec)
    assert anchors[0][1] == 1.0 and anchors[-1][1] == 1.0 and max(s for _, s in anchors) > 1.0
    assert anchors[0][0] < spec.hinge_radius_mm < anchors[-1][0]
    assert sb.zone_anchors(d, clevis.ClevisSpec(hinge_radius_mm=2 * 4.0 * IN)) == []     # plates: no thickened zone
