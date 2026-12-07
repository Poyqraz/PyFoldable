"""Levers of the blended joint's profile and holes added on 2026-12-05: the blend law, the cove as a field, the hole-rim relief."""
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from pyfoldable.prototype import clevis

ROOT = Path(__file__).resolve().parents[2]
CT4 = ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen/spec.json"


@pytest.fixture(scope="module")
def spec():
    return clevis.ClevisSpec(**json.loads(CT4.read_text(encoding="utf-8"))["clevis"])


def test_the_new_fields_leave_every_existing_identity_alone_and_a_changed_one_is_a_new_joint(spec):
    d = clevis.reference_design(ROOT)
    assert clevis.identity(d, spec).startswith("3294b58688e6")                                   # the issued CT4 joint
    land = replace(spec, seat_radius_mm=6.5, seat_land=True)
    assert clevis.identity(d, land).startswith("c178144600dc")                                   # a seat land as built on 2026-12-04 (cove 1 mm)
    assert (spec.seat_cove_mm, spec.hole_relief_mm, spec.blend) == (1.0, 0.0, "cosine")
    ids = {clevis.identity(d, x) for x in (land, replace(land, seat_cove_mm=0.6), replace(land, hole_relief_mm=0.3), replace(land, blend="quintic"))}
    assert len(ids) == 4
    for bad in (dict(blend="linear"), dict(hole_relief_mm=-0.1), dict(hole_relief_mm=0.5 * spec.cheek_mm + 0.01), dict(seat_cove_mm=0.0),
                dict(hole_relief_mm=0.25 * spec.tongue_mm + 0.01),     # the tongue keeps at least half its thickness as straight bore
                dict(seat_cove_mm=3.01)):
        assert clevis.validate(d, replace(land, **bad)), bad
    assert not clevis.validate(d, replace(land, hole_relief_mm=0.25 * spec.tongue_mm))
    assert clevis.identity(d, replace(spec, seat_cove_mm=0.6)) == clevis.identity(d, spec)       # no land: the cove does nothing, and names nothing


def _second_difference_jump(scale_of, v, h=0.05, r0=0.0):
    """Jump of the second derivative of the thickness scale across the station v (central differences on each side)."""
    f = lambda x: scale_of(r0 + x)                                                                # noqa: E731
    left = (f(v - 2 * h) - 2 * f(v - h) + f(v)) / h ** 2
    right = (f(v) - 2 * f(v + h) + f(v + 2 * h)) / h ** 2
    return abs(right - left)


def test_the_quintic_blend_is_curvature_continuous_where_the_cosine_one_only_has_a_continuous_slope(spec):
    d = clevis.reference_design(ROOT)
    cos_of, pts = clevis.zone_scale(d, spec)
    qui_of, pts_q = clevis.zone_scale(d, replace(spec, blend="quintic"))
    assert pts == pts_q                                                                           # the same stations and scales: only the law between them
    r0 = spec.hinge_radius_mm
    for v, s in pts:
        assert cos_of(r0 + v) == pytest.approx(s) and qui_of(r0 + v) == pytest.approx(s)
    ends = [pts[0][0], pts[-1][0]]                                                                # where the blade returns to its reference section
    for v in ends:
        slope = lambda f: abs(f(r0 + v + 1e-3) - f(r0 + v - 1e-3)) / 2e-3                         # noqa: E731
        assert slope(cos_of) < 1e-3 and slope(qui_of) < 1e-3                                      # both leave tangentially
        coarse, fine = (_second_difference_jump(cos_of, v, h=h, r0=r0) for h in (0.05, 0.0125))
        assert coarse > 5e-3 and fine > 0.8 * coarse                                              # the cosine law jumps in curvature there, at any step
    for v, _ in pts:
        # the quintic law does not: what the differences show is the third derivative times the step, so it goes away with the step
        coarse, fine = (_second_difference_jump(qui_of, v, h=h, r0=r0) for h in (0.05, 0.0125))
        assert fine <= 0.35 * coarse + 1e-12, (v, coarse, fine)
    # monotone between stations: no overshoot beyond the two scales it joins
    for (v0, s0), (v1, s1) in zip(pts, pts[1:]):
        mid = [qui_of(r0 + v0 + t * (v1 - v0)) for t in np.linspace(0, 1, 21)]
        assert min(s0, s1) - 1e-9 <= min(mid) and max(mid) <= max(s0, s1) + 1e-9


def test_the_hole_relief_takes_the_rims_off_and_leaves_the_stated_straight_bearing(spec):
    pytest.importorskip("build123d")
    d, c = clevis.reference_design(ROOT), 0.3
    sharp = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    eased = clevis.build(d, replace(spec, name="CT4-hr", hole_relief_mm=c), stub_mm=clevis.SPECIMEN_STUB_MM)
    rh = 0.5 * spec.hole_diameter_mm
    ring = math.pi * c * c * (rh + c / 3.0)                                                       # volume of one chamfer ring (Pappus)
    assert clevis.volume(sharp["outer"]) - clevis.volume(eased["outer"]) == pytest.approx(2 * ring, rel=0.05)      # both tongue faces
    assert clevis.volume(sharp["inner"]) - clevis.volume(eased["inner"]) == pytest.approx(2 * ring, rel=0.05)      # the slot side of both cheeks
    m = eased["meta"]["hole_relief"]
    assert m == {"chamfer_mm": c, "tongue_straight_bearing_mm": pytest.approx(spec.tongue_mm - 2 * c), "cheek_straight_bearing_mm": pytest.approx(spec.cheek_mm - c)}
    assert sharp["meta"]["hole_relief"] is None
    # the chamfers open toward the faces they are on: a point just under a face is cut away, one deeper at the same radius is not
    b3d, loc = pytest.importorskip("build123d"), eased["meta"]["location"]
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm
    at = lambda r, w: (loc * b3d.Pos(0.0, r, w)).position                                          # noqa: E731  on the span line through the pin
    r = rh + 0.5 * c
    for body, face, into in (("outer", 0.5 * spec.tongue_mm, -1.0), ("outer", -0.5 * spec.tongue_mm, 1.0), ("inner", slot, 1.0), ("inner", -slot, -1.0)):
        near, deep = at(r, face + into * 0.25 * c), at(r, face + into * 0.75 * c)
        assert sharp[body].is_inside(near) and sharp[body].is_inside(deep), (body, face)
        assert not eased[body].is_inside(near) and eased[body].is_inside(deep), (body, face)


def test_the_envelope_law_runs_one_ramp_over_the_knuckle_stations_with_no_plateau_before_the_peak(spec):
    """Cosine and quintic ease from station to station with zero slope at each, which leaves a ripple past the hole."""
    d = clevis.reference_design(ROOT)
    qui_of, pts_q = clevis.zone_scale(d, replace(spec, blend="quintic"))
    spl_of, pts = clevis.zone_scale(d, replace(spec, blend="envelope"))
    assert [p for i, p in enumerate(pts) if i != 2] == [p for i, p in enumerate(pts_q) if i != 2]     # every station but the pin's keeps its scale
    (v_r, k_r), (v_p, k_p), (v_h, k_h) = pts[1:4]
    assert k_p >= pts_q[2][1] and k_p == pytest.approx(max(pts_q[2][1], k_r + (k_h - k_r) * (v_p - v_r) / (v_h - v_r)))   # the pin's station on the ramp
    r0 = spec.hinge_radius_mm
    for v, s in pts:
        assert spl_of(r0 + v) == pytest.approx(s, abs=1e-9)                                       # it passes through every station's own scale
    for v in (pts[0][0], pts[-1][0]):                                                             # leaves and rejoins the blade with no slope and no curvature
        assert abs(spl_of(r0 + v + 1e-3) - spl_of(r0 + v - 1e-3)) / 2e-3 < 1e-3
        coarse, fine = (_second_difference_jump(spl_of, v, h=h, r0=r0) for h in (0.05, 0.0125))
        assert fine <= 0.35 * coarse + 1e-12
    grid = np.linspace(pts[0][0], pts[-1][0], 2001)
    k = np.array([spl_of(r0 + v) for v in grid])
    assert k.min() >= 1.0 - 1e-9 and k.max() <= max(s for _, s in pts) + 1e-9                     # no dip under the blade, nothing above its own stations
    slope = lambda f, v: (f(r0 + v + 1e-3) - f(r0 + v - 1e-3)) / 2e-3                             # noqa: E731
    assert slope(spl_of, v_r) > 1e-4 and abs(slope(qui_of, v_r)) < 1e-6                           # no plateau at the root station; the eased law has one
    curv = lambda f: np.abs(np.gradient(np.gradient(np.array([f(r0 + v) for v in grid]), grid), grid))   # noqa: E731
    inside = (grid > v_r + 1.0) & (grid < v_h - 0.5)                                              # over the knuckle, up to the peak past the hole
    assert curv(spl_of)[inside].max() < 0.5 * curv(qui_of)[inside].max()                          # the ripple of the station-to-station law is gone
    assert clevis.identity(d, replace(spec, blend="envelope")) not in {clevis.identity(d, spec), clevis.identity(d, replace(spec, blend="quintic"))}
    assert not clevis.validate(d, replace(spec, blend="envelope"))


def test_the_new_travel_and_land_fields_keep_every_identity_and_are_bounded(spec):
    d = clevis.reference_design(ROOT)
    assert (spec.fold_relief_deg, spec.face_land_mm) == (0.0, 0.0)
    assert clevis.identity(d, spec).startswith("3294b58688e6")
    assert len({clevis.identity(d, x) for x in (spec, replace(spec, fold_relief_deg=10.0), replace(spec, face_land_mm=9.0))}) == 3
    for bad in (dict(fold_relief_deg=-1.0), dict(fold_relief_deg=15.1), dict(face_land_mm=0.5 * spec.hole_diameter_mm + 0.9), dict(face_land_mm=spec.lap_radius_mm)):
        assert clevis.validate(d, replace(spec, **bad)), bad
    assert not clevis.validate(d, replace(spec, fold_relief_deg=10.0, face_land_mm=0.5 * spec.hole_diameter_mm + 4.0))


def test_the_fold_relief_cuts_the_shoulder_corner_and_the_face_lands_take_the_rubbing_area_down(spec):
    pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    base = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    more = clevis.build(d, replace(spec, name="CT4-fr10", fold_relief_deg=10.0), stub_mm=clevis.SPECIMEN_STUB_MM)
    assert more["meta"]["design_travel_deg"] == pytest.approx(base["meta"]["design_travel_deg"] + 10.0)
    assert more["meta"]["fold_relief"]["deg"] == 10.0 and base["meta"]["fold_relief"] is None
    lost = clevis.volume(base["outer"]) - clevis.volume(more["outer"])
    assert 0.0 < lost < 0.05 * clevis.volume(base["outer"])                                       # a corner of the shoulder, not a piece of the blade
    # the tail's pocket runs as much further; on this joint that part of the sector holds no clevis material, so nothing more is cut
    assert clevis.volume(more["inner"]) == pytest.approx(clevis.volume(base["inner"]), rel=1e-6)
    # what the cut is: the wedge beyond the wall circle from the corner back by the relief angle. Its gain in fold is not asserted:
    # on a thick section the first contact lies further along the shoulder than the corner (the 660 mm rotor gains 0.35 deg for 10)
    b3d0 = pytest.importorskip("build123d")
    _, _, sector = clevis._local(b3d0)
    fr, Rw = base["meta"]["frame"], spec.wall_radius_mm
    phi = math.degrees(math.acos(-clevis.fold_edge_distance(fr, spec) / Rw if spec.fold > 0 else clevis.fold_edge_distance(fr, spec) / Rw))
    lo, hi = (phi - 9.0, phi - 1.0) if spec.fold > 0 else (phi + 1.0, phi + 9.0)
    probe = clevis._w(sector(Rw + 0.2, Rw + 2.0, lo, hi, -50.0, 50.0)).Moved(base["meta"]["location"].wrapped)
    assert clevis.volume(clevis._bool("&", base["outer"], probe)) > 1.0                           # the shoulder is there as issued
    assert clevis.volume(clevis._bool("&", more["outer"], probe)) == pytest.approx(0.0, abs=1e-6)  # and gone with the relief
    # face lands: an annular land around the hole on the slot side of both cheeks; outside it the cheek face is set back
    r_land = 0.5 * spec.hole_diameter_mm + 4.0
    land = clevis.build(d, replace(spec, name="CT4-land", face_land_mm=r_land), stub_mm=clevis.SPECIMEN_STUB_MM)
    m = land["meta"]["face_land"]
    assert m["radius_mm"] == r_land and m["relief_mm"] == clevis.FACE_LAND_RELIEF_MM and base["meta"]["face_land"] is None
    assert clevis.volume(land["outer"]) == pytest.approx(clevis.volume(base["outer"]), rel=1e-9)  # the tongue is untouched
    gone = clevis.volume(base["inner"]) - clevis.volume(land["inner"])
    assert 0.0 < gone <= 2.0 * clevis.FACE_LAND_RELIEF_MM * math.pi * (spec.lap_radius_mm ** 2 - r_land ** 2) * 1.001
    b3d, loc = pytest.importorskip("build123d"), land["meta"]["location"]
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm
    at = lambda r, w: (loc * b3d.Pos(0.0, r, w)).position                                         # noqa: E731  on the span line through the pin
    for sgn in (1.0, -1.0):
        on_land = at(r_land - 1.0, sgn * (slot + 0.5 * clevis.FACE_LAND_RELIEF_MM))
        off_land = at(r_land + 2.0, sgn * (slot + 0.5 * clevis.FACE_LAND_RELIEF_MM))
        assert land["inner"].is_inside(on_land) and not land["inner"].is_inside(off_land) and base["inner"].is_inside(off_land)


def test_the_catalogue_pivot_is_the_same_stack_with_sizes_that_were_read_on_a_source():
    """S5C: the S5 stack resolved into parts whose sizes were read on standard tables and catalogue sheets (2026-12-05)."""
    from pyfoldable.prototype import clevis_kit
    s5, s5c = clevis_kit.PIVOT_HARDWARE["S5"], clevis_kit.PIVOT_HARDWARE["S5C"]
    assert s5["washer"]["note"].startswith("bore 5.3, outside 12, thickness 1: not the ISO 7089")       # the earlier entry is untouched
    for part in ("sleeve", "washer", "screw", "nut"):
        assert s5c[part]["source"].startswith("http") or "drawing" in s5c[part]["source"], part            # every part names where its size comes from
    assert (s5c["washer"]["outer_diameter_mm"], s5c["washer"]["bore_mm"], s5c["washer"]["thickness_mm"]) == (12.0, 5.3, 1.0)
    assert (s5c["screw"]["head_diameter_mm"], s5c["screw"]["head_height_mm"], s5c["nut"]["across_flats_mm"], s5c["nut"]["height_mm"]) == (9.5, 2.75, 8.0, 2.7)
    assert s5c["sleeve"]["outer_diameter_mm"] == 8.0 and s5c["sleeve"]["bore_mm"] == 5.6 and s5c["seat_radius_mm"] == 7.0
    a, b = clevis_kit.pivot_retention("S5"), clevis_kit.pivot_retention("S5C")
    assert {k: v for k, v in a.items() if k != "hardware"} == {k: v for k, v in b.items() if k != "hardware"} and b["hardware"] == "S5C"
    f = clevis_kit.pivot_float("S5C", hole_diameter_mm=8.2)
    # the washer's largest offset from the hole's centre: sleeve in the hole, screw in the sleeve, washer on the screw, all at their limits
    assert f["washer_offset_from_hole_centre_mm"]["largest"] == pytest.approx(0.1 + 0.5 * (5.6 - 4.826) + 0.5 * (5.48 - 4.826))
    assert f["rim_margin_in_seat_ring_mm"]["least"] == pytest.approx(7.0 - 6.0 - f["washer_offset_from_hole_centre_mm"]["largest"]) and f["rim_margin_in_seat_ring_mm"]["least"] > 0.0
    assert clevis_kit.pivot_float("S5", hole_diameter_mm=8.2, seat_radius_mm=6.5)["rim_margin_in_seat_ring_mm"]["nominal"] == pytest.approx(0.5 - 0.1 - 0.05 - 0.15)


def test_the_washer_bore_can_leave_the_sleeve_bore_and_the_float_says_by_how_much():
    """A washer hole larger than the screw sits off the sleeve's axis: part of the sleeve's end ring is then under the hole, not under steel."""
    from pyfoldable.prototype import clevis_kit
    f = clevis_kit.pivot_float("S5C", hole_diameter_mm=8.2)
    assert "washer_covers_sleeve_end" not in f                                                    # it was true for any screw thinner than the sleeve's bore
    off = {"nominal": 0.5 * (5.6 - 5.0) + 0.5 * (5.3 - 5.0), "largest": 0.5 * (5.6 - 4.826) + 0.5 * (5.48 - 4.826)}   # washer from the sleeve's axis
    end = f["sleeve_end"]
    assert end["ring_width_mm"] == pytest.approx(0.5 * (8.0 - 5.6))
    assert end["washer_hole_past_the_sleeve_bore_mm"]["nominal"] == pytest.approx(0.5 * 5.3 + off["nominal"] - 0.5 * 5.6)
    assert end["washer_hole_past_the_sleeve_bore_mm"]["largest"] == pytest.approx(0.5 * 5.48 + off["largest"] - 0.5 * 5.6)
    assert end["bearing_width_at_the_worst_point_mm"]["least"] == pytest.approx(1.2 - end["washer_hole_past_the_sleeve_bore_mm"]["largest"])
    assert 0.0 < end["bearing_width_at_the_worst_point_mm"]["least"] < end["bearing_width_at_the_worst_point_mm"]["nominal"] < 1.2
    assert "sleeve" in f["not_included"] and "ISO 2768" in f["not_included"]                       # its own outer diameter and length tolerance


def test_validate_answers_with_a_list_when_an_envelope_zone_has_no_length(spec):
    d = clevis.reference_design(ROOT)
    for bad in (dict(zone_out_mm=0.0), dict(zone_in_mm=0.0)):
        errs = clevis.validate(d, replace(spec, blend="envelope", **bad))                           # used to divide by zero
        assert errs and any("pozitif" in e for e in errs), bad


def test_a_far_side_tongue_states_the_bed_normal_of_the_pose_it_is_exported_in(spec):
    issued, far = clevis.print_layer_axes(spec), clevis.print_layer_axes(spec, tongue_flat="far_side")
    assert far["clevis"] == issued["clevis"] and far["pin"] == issued["pin"]
    assert far["tongue"]["axis"] == issued["tongue"]["axis"] == 0                                # the same layer line: along the chord
    assert far["tongue"]["bed_normal_hinge"] == [-x for x in issued["tongue"]["bed_normal_hinge"]]   # the other edge is down
    assert abs(far["tongue"]["turn_about_v_deg"]) == 90.0 and far["tongue"]["turn_about_v_deg"] == -issued["tongue"]["turn_about_v_deg"]
    with pytest.raises(ValueError):
        clevis.print_layer_axes(spec, tongue_flat="top")


def test_a_far_side_tongue_flat_keeps_the_real_fold_side_edge_and_the_gauge_gives_the_clevis_edge_back(spec):
    """The issued specimen's print flat removes the edge that ends the rotor's fold, on both parts: its fold end is not the rotor's."""
    pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    old = clevis.specimen(d, spec)
    new = clevis.specimen(d, spec, tongue_flat="far_side")
    u_of = lambda sp, key: (sp["meta"]["location"].inverse() * sp[key]).bounding_box()            # noqa: E731  extents in the hinge frame
    edge = old["meta"]["edge_u_mm"]                                                              # the fold-side flat (negative u for this forward fold)
    assert spec.fold > 0 and u_of(old, "outer").min.X == pytest.approx(edge, abs=0.05)            # issued: the tongue part stands on the fold-side flat
    far = new["meta"]["tongue_edge_u_mm"]
    assert far > 0 and u_of(new, "outer").max.X == pytest.approx(far, abs=0.05)                   # now it stands on a flat at the far edge
    assert u_of(new, "outer").min.X < edge - 0.5                                                  # and its fold-side edge is the blade's own again
    # the flat is the blade's own cut edge along the part, not the load tab's side face alone
    flat = [f for f in (new["meta"]["location"].inverse() * new["outer"]).faces()
            if f.bounding_box().min.X > far - 1e-3 and f.bounding_box().size.X < 1e-3]
    tab_side = clevis.TAB_MM[1] * clevis.TAB_MM[2]
    assert sum(f.area for f in flat) > 1.5 * tab_side and max(f.bounding_box().size.Y for f in flat) > 2.0 * clevis.TAB_MM[1]
    assert new["meta"]["tongue_flat"] == "far_side" and old["meta"]["tongue_flat"] == "fold_side" and old.get("edge_gauge") is None
    assert clevis.volume(new["inner"]) == pytest.approx(clevis.volume(old["inner"]), rel=1e-9)    # the clevis part is the issued one
    # the gauge is the clevis material the flat cut off: with it the clevis has its joint's volume inside the specimen's length again
    whole = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    gauge = new["edge_gauge"]
    assert clevis.volume(gauge) > 1.0 and u_of(new, "edge_gauge").max.X == pytest.approx(edge, abs=0.05)
    assert clevis.volume(clevis._bool("&", gauge, whole["inner"])) == pytest.approx(clevis.volume(gauge), rel=1e-3)
    # in its print pose the flat is what lies on the bed (the turn print_layer_axes states, as print_oriented applies it)
    _, printed = clevis.print_oriented(new)
    on_bed = [f for f in printed.faces() if f.bounding_box().max.Z < 1e-3]
    assert printed.bounding_box().min.Z == pytest.approx(0.0, abs=1e-6) and sum(f.area for f in on_bed) > 1.5 * tab_side
    assert far - 0.5 * spec.hole_diameter_mm >= spec.hole_diameter_mm                               # the cut stays a hole diameter clear of the bore
    with pytest.raises(ValueError):
        clevis.specimen(d, spec, tongue_flat="top")


def test_the_fold_stop_fields_keep_every_identity_and_are_bounded(spec):
    d = clevis.reference_design(ROOT)
    assert (spec.fold_stop_deg, spec.fold_stop_pad_mm, spec.tip_loft) == (0.0, 2.5, "grid")
    assert clevis.identity(d, spec).startswith("3294b58688e6")                                   # the issued CT4 joint
    assert clevis.identity(d, replace(spec, fold_stop_pad_mm=1.0)) == clevis.identity(d, spec)   # no stop: its pad names nothing
    stop = replace(spec, fold_stop_deg=95.0)
    assert len({clevis.identity(d, x) for x in (spec, stop, replace(stop, fold_stop_pad_mm=1.0), replace(spec, tip_loft="stations"))}) == 4
    assert not clevis.validate(d, stop) and not clevis.validate(d, replace(stop, fold_stop_pad_mm=0.0))
    for bad in (dict(fold_stop_deg=59.9), dict(fold_stop_deg=150.1), dict(fold_stop_deg=95.0, fold_relief_deg=5.0),
                dict(fold_stop_deg=95.0, fold_stop_pad_mm=-0.1), dict(fold_stop_deg=95.0, fold_stop_pad_mm=6.1),
                dict(fold_stop_deg=95.0, fold_stop_pad_mm=0.5),                                  # a pad is at least 1 mm long, or there is none
                dict(fold_stop_deg=95.0, fold=-1, pin_x_mm=3.0), dict(tip_loft="smooth")):
        assert clevis.validate(d, replace(spec, **bad)), bad


def test_the_fold_stop_is_a_bounded_bite_with_a_pad_that_meets_a_facet_at_the_stop_angle(spec):
    """More fold is paid for where the two leading-edge corners meet beyond the wall circle: a bite of the outer blade's shoulder
    corner bounded by the inner blade's outline at the stop pose, a pad left on it and a small facet on the inner blade's nose."""
    pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    plan = clevis.fold_plan(d, spec)
    t0 = plan["first_contact_deg"]                                                               # where the two plan outlines meet on the wall circle
    assert plan["free_fold_by_radius_deg"][0][1] == pytest.approx(t0) and plan["free_fold_by_radius_deg"][-1][1] > t0 + 5.0   # more radius, more fold
    stop_deg = float(round(t0)) + 9.0
    base = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    new = clevis.build(d, replace(spec, name="CT4-stop", fold_stop_deg=stop_deg), stub_mm=clevis.SPECIMEN_STUB_MM)
    bare = clevis.build(d, replace(spec, name="CT4-bite", fold_stop_deg=stop_deg, fold_stop_pad_mm=0.0), stub_mm=clevis.SPECIMEN_STUB_MM)
    common = lambda j, deg: clevis.volume(clevis._bool("&", j["inner"], clevis.outer_at(j, j["spec"].fold * deg)))   # noqa: E731
    assert common(base, t0 - 1.0) == pytest.approx(0.0, abs=1e-6) and common(base, t0 + 1.5) > 1e-3   # the solids touch where the plan says
    assert common(base, stop_deg - 0.3) > 1.0                                                     # as issued the joint is far into itself there
    m = new["meta"]["fold_stop"]
    assert new["meta"]["design_travel_deg"] == stop_deg and m["stop_deg"] == stop_deg and m["clearance_mm"] == clevis.FOLD_STOP_CLEAR_MM
    assert common(new, stop_deg - 0.3) == pytest.approx(0.0, abs=1e-6)                             # free up to the stop
    assert common(new, stop_deg + 0.4) > 1e-3                                                      # and the pad is on its facet just past it
    assert common(bare, stop_deg + 0.4) == pytest.approx(0.0, abs=1e-6)                            # without the pad nothing touches yet:
    later = math.degrees(clevis.FOLD_STOP_CLEAR_MM / spec.wall_radius_mm)                         # the clearance as an angle at the wall radius
    assert common(bare, stop_deg + 4.0 * later) > 1e-3                                             # the bite's face follows with its clearance
    # with the pin's in-plane float the stop is still the first contact: nothing of the shoulder is left within the float's
    # reach of the inner blade's nose on the way, and the pad does not catch the end of its facet as it comes in obliquely
    fr = new["meta"]["frame"]
    e1, e2 = (np.array(fr[k], dtype=float) for k in ("e1", "e2"))
    early = math.degrees(0.19 / spec.wall_radius_mm)                                               # how much earlier the float lets the pad land
    for deg in (0.5 * (t0 + stop_deg), stop_deg - 3.0 * early, stop_deg - 1.6 * early):
        for k in range(8):
            v = 0.19 * (math.cos(0.25 * math.pi * k) * e1 + math.sin(0.25 * math.pi * k) * e2)
            moved = clevis.outer_at(new, spec.fold * deg).translate(tuple(float(x) for x in v))
            assert clevis.volume(clevis._bool("&", new["inner"], moved)) == pytest.approx(0.0, abs=1e-6), (deg, 45 * k)
    # bounded: a corner of the shoulder inside fixed limits (reach, sector, arc), and the inner blade loses a facet only with a pad
    assert 0.0 < m["reach_mm"] < clevis.FOLD_STOP_MAX_REACH_MM == m["max_reach_mm"] == 8.0
    lo, hi = m["sector_deg"]
    assert 0.0 < lo < hi < 360.0                                         # a forward fold's corner: no wrap of the polar angle
    _, _, pie = clevis._local(pytest.importorskip("build123d"))
    outside = clevis._w(clevis._bool("-", pie(0.5, 400.0, 0.0, 360.0, -50.0, 50.0), pie(0.4, 401.0, lo, hi, -51.0, 51.0))).Moved(base["meta"]["location"].wrapped)
    assert clevis.volume(clevis._bool("&", new["outer"], outside)) == pytest.approx(clevis.volume(clevis._bool("&", base["outer"], outside)), abs=0.01)
    lost = clevis.volume(base["outer"]) - clevis.volume(new["outer"])
    assert 0.0 < lost < 0.03 * clevis.volume(base["outer"]) and lost == pytest.approx(m["removed_outer_mm3"], rel=1e-6)
    b3d = pytest.importorskip("build123d")
    _, _, sector = clevis._local(b3d)
    far = clevis._w(sector(spec.wall_radius_mm + m["reach_mm"] + 0.3, 400.0, 0.0, 360.0, -50.0, 50.0)).Moved(base["meta"]["location"].wrapped)
    assert clevis.volume(clevis._bool("&", new["outer"], far)) == pytest.approx(clevis.volume(clevis._bool("&", base["outer"], far)), abs=0.01)
    assert 0.0 < clevis.volume(base["inner"]) - clevis.volume(new["inner"]) < 5.0
    assert clevis.volume(bare["inner"]) == pytest.approx(clevis.volume(base["inner"]), abs=0.01) and bare["meta"]["fold_stop"]["pad_mm"] == 0.0
    assert 0.0 < m["bite_arc_deg"] <= clevis.FOLD_STOP_MAX_ARC_DEG and m["plan_first_contact_deg"] == pytest.approx(t0)
    with pytest.raises(ValueError, match="arc"):                                                  # too much of the shoulder's arc: refused before any cut
        clevis._fold_stop_tools(pytest.importorskip("build123d"), d, replace(spec, fold_stop_deg=float(round(t0)) + 30.0), clevis.frame(d, spec))
    with pytest.raises(ValueError, match="forward fold"):
        clevis.fold_plan(d, replace(spec, fold=-1))
    limit = clevis.FOLD_STOP_MAX_REACH_MM                                 # the same stop under a reach limit it exceeds: refused, not built
    clevis.FOLD_STOP_MAX_REACH_MM = 0.5 * m["reach_mm"]
    try:
        with pytest.raises(ValueError, match="not a corner relief"):
            clevis.build(d, replace(spec, name="CT4-reach", fold_stop_deg=stop_deg), stub_mm=clevis.SPECIMEN_STUB_MM)
    finally:
        clevis.FOLD_STOP_MAX_REACH_MM = limit
    with pytest.raises(ValueError):                                                               # a stop inside the joint's own travel has nothing to cut
        clevis.build(d, replace(spec, name="CT4-early", fold_stop_deg=float(round(t0)) - 3.0), stub_mm=clevis.SPECIMEN_STUB_MM)
