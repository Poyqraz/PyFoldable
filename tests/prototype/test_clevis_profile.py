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


def test_a_far_side_flat_on_both_parts_keeps_the_pad_and_its_facet_and_the_specimen_folds_to_the_stop(spec):
    """With the tongue's flat at the far edge the clevis's own flat still took the nose that carries the stop's facet: the two
    faces of the folded-position stop were never on the two assembled parts. With both flats at the far edge they are."""
    b3d = pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    stop_deg = float(round(clevis.fold_plan(d, spec)["first_contact_deg"])) + 9.0
    stop = replace(spec, name="CT4-stop", fold_stop_deg=stop_deg)
    gauge = clevis.specimen(d, stop, tongue_flat="far_side")
    both = clevis.specimen(d, stop, tongue_flat="far_side", clevis_flat="far_side")
    common = lambda sp, deg: clevis.volume(clevis._bool("&", sp["inner"], clevis.outer_at(sp, stop.fold * deg)))   # noqa: E731
    assert common(gauge, stop_deg + 0.4) == pytest.approx(0.0, abs=1e-6)                           # the facet lies on the gauge: the two parts pass the stop
    assert common(both, stop_deg - 0.3) == pytest.approx(0.0, abs=1e-6) and common(both, stop_deg + 0.4) > 1e-3   # now the pad lands on it
    assert common(both, 0.0) == pytest.approx(0.0, abs=1e-6)
    # the clevis part loses only what lies beyond its far flat; its fold-side edge is the joint's own, and no gauge is made
    m, back = both["meta"], both["meta"]["location"].inverse()
    far = m["clevis_edge_u_mm"]
    whole = clevis.build(d, stop, stub_mm=clevis.SPECIMEN_STUB_MM)
    lost = clevis._bool("-", whole["inner"], both["inner"])
    assert spec.fold > 0 and far > 0 and clevis.volume(lost) > 0.5 and (back * b3d.Compound(clevis._w(lost))).bounding_box().min.X > far - 0.05
    assert (back * both["inner"]).bounding_box().min.X < m["edge_u_mm"] - 0.5
    assert both.get("edge_gauge") is None and gauge["edge_gauge"] is not None
    assert (m["clevis_flat"], m["tongue_flat"], gauge["meta"]["clevis_flat"]) == ("far_side", "far_side", "fold_side")
    assert clevis.volume(both["outer"]) == pytest.approx(clevis.volume(gauge["outer"]), rel=1e-9)   # the tongue part is the far-side one
    assert far - 0.5 * spec.hole_diameter_mm >= spec.hole_diameter_mm                               # the cut stays a hole diameter clear of the bore
    # both parts stand on their far flats: the same bed normal, and the clevis's flat is what lies on the bed
    axes = clevis.print_layer_axes(stop, tongue_flat="far_side", clevis_flat="far_side")
    assert axes["clevis"]["bed_normal_hinge"] == axes["tongue"]["bed_normal_hinge"] == [-x for x in clevis.print_layer_axes(stop)["clevis"]["bed_normal_hinge"]]
    printed, _ = clevis.print_oriented(both)
    on_bed = [f for f in printed.faces() if f.bounding_box().max.Z < 1e-3]
    assert printed.bounding_box().min.Z == pytest.approx(0.0, abs=1e-6) and sum(f.area for f in on_bed) > 0.5 * clevis.CLAMP_MM * spec.thickness_mm
    for bad in (dict(clevis_flat="far_side"), dict(tongue_flat="far_side", clevis_flat="top")):   # only together with the tongue's
        with pytest.raises(ValueError):
            clevis.specimen(d, stop, **bad)
    with pytest.raises(ValueError):
        clevis.print_layer_axes(stop, clevis_flat="far_side")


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


def test_the_bites_inboard_end_takes_a_root_radius_by_removal(spec):
    """The bite's plane leaves the tongue's rim at a sharp inside corner through the tongue's layer, and the contact solutions put
    the tongue's governing tension at that corner. ``fold_stop_root_mm`` rounds it by removal only: a cylinder along the pin
    through the corner. Nothing is added, so the inner blade, the pad, its facet and the clearance at the stop stay as they are."""
    b3d = pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    stop_deg = float(round(clevis.fold_plan(d, spec)["first_contact_deg"])) + 9.0
    sharp = replace(spec, name="CT4-stop", fold_stop_deg=stop_deg)
    rooted = replace(sharp, name="CT4-root", fold_stop_root_mm=1.0)
    assert spec.fold_stop_root_mm == 0.0 and clevis.identity(d, replace(sharp, name="CT4-root")) != clevis.identity(d, rooted)
    assert clevis.identity(d, replace(spec, fold_stop_root_mm=0.0)).startswith("3294b58688e6")       # off: the issued joint's identity
    assert not clevis.validate(d, rooted)
    for bad in (dict(fold_stop_root_mm=1.0), dict(fold_stop_deg=stop_deg, fold_stop_root_mm=0.3), dict(fold_stop_deg=stop_deg, fold_stop_root_mm=1.3),
                dict(fold_stop_deg=stop_deg, fold_stop_root_mm=float("nan"))):
        assert clevis.validate(d, replace(spec, **bad)), bad                                         # only with a stop; 0 or 0.5 to 1.2 mm
    a, b = (clevis.build(d, s, stub_mm=clevis.SPECIMEN_STUB_MM) for s in (sharp, rooted))
    assert a["meta"]["fold_stop"]["root"] is None
    root = b["meta"]["fold_stop"]["root"]
    u, v = root["apex_mm"]
    assert root["radius_mm"] == 1.0 and math.hypot(u, v) == pytest.approx(spec.lap_radius_mm - 0.01, abs=0.02)      # on the tongue's rim
    lo, hi = b["meta"]["fold_stop"]["sector_deg"]
    assert lo < math.degrees(math.atan2(v, u)) % 360.0 < hi
    disc, _, _ = clevis._local(b3d)
    rod = lambda r: clevis._w(b3d.Pos(u, v, 0.0) * disc(r, -50.0, 50.0)).Moved(b["meta"]["location"].wrapped)     # noqa: E731
    vol = lambda j, r, op="&": clevis.volume(clevis._bool(op, j["outer"], rod(r)))                                   # noqa: E731
    assert vol(a, 0.95) > 0.5                                             # as issued the corner is full of material on three sides
    assert vol(b, 0.95) == pytest.approx(0.0, abs=1e-6)                   # rounded: none within the radius of the corner's line
    assert vol(b, 1.05, "-") == pytest.approx(vol(a, 1.05, "-"), abs=0.01)                          # and nothing else changed
    lost = clevis.volume(a["outer"]) - clevis.volume(b["outer"])
    assert 0.5 < lost < math.pi * 1.0 ** 2 * spec.thickness_mm    # only removed, and less than the whole cylinder through the knuckle
    assert clevis.volume(b["inner"]) == pytest.approx(clevis.volume(a["inner"]), abs=1e-6)
    common = lambda j, deg: clevis.volume(clevis._bool("&", j["inner"], clevis.outer_at(j, j["spec"].fold * deg)))   # noqa: E731
    assert common(b, stop_deg - 0.3) == pytest.approx(0.0, abs=1e-6)      # the stop is the same stop: free before it,
    assert common(b, stop_deg + 0.4) == pytest.approx(common(a, stop_deg + 0.4), rel=1e-6) and common(b, stop_deg + 0.4) > 1e-3   # the pad on its facet after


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


def test_the_fill_fields_keep_every_identity_and_are_bounded(spec):
    d = clevis.reference_design(ROOT)
    assert (spec.cheek_fill_mm, spec.tongue_fill_mm) == (0.0, 0.0)
    assert clevis.identity(d, spec).startswith("3294b58688e6")                                   # the issued CT4 joint
    ids = {clevis.identity(d, x) for x in (spec, replace(spec, cheek_fill_mm=0.8), replace(spec, cheek_fill_mm=1.2), replace(spec, tongue_fill_mm=0.8),
                                             replace(spec, cheek_fill_mm=0.8, tongue_fill_mm=0.8))}
    assert len(ids) == 5
    assert spec.tongue_fill_flush is False and clevis.identity(d, replace(spec, tongue_fill_mm=0.8, tongue_fill_flush=True)) not in ids
    assert not clevis.validate(d, replace(spec, cheek_fill_mm=0.8, tongue_fill_mm=0.8))
    assert not clevis.validate(d, replace(spec, tongue_fill_mm=0.8, tongue_fill_flush=True))
    assert clevis.validate(d, replace(spec, tongue_fill_flush=True))                               # only with a tongue fill
    for bad in (dict(cheek_fill_mm=0.3), dict(cheek_fill_mm=2.1), dict(cheek_fill_mm=-0.1), dict(tongue_fill_mm=0.3), dict(tongue_fill_mm=2.1),
                dict(cheek_fill_mm=0.8, skin="plates"), dict(tongue_fill_mm=0.8, skin="plates")):
        assert clevis.validate(d, replace(spec, **bad)), bad


def test_a_fill_region_is_read_on_the_sections_and_runs_past_an_edge_it_comes_close_to(spec):
    """The outline of a fill is a polygon with planar walls, like the cheek band, not the kernel's cut of the loft: a wall that
    follows the nose's skin made the whole inner blade an invalid solid (the short joint built, the full blade did not)."""
    d = clevis.reference_design(ROOT)
    fr = clevis.frame(d, spec)
    scale_of, _ = clevis.zone_scale(d, spec, fr)
    Rw, slot = spec.wall_radius_mm, 0.5 * spec.tongue_mm + spec.axial_gap_mm
    area = lambda p: 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]))   # noqa: E731
    mid = clevis.fill_regions(d, spec, fr, scale_of, 0.0, 0.0, -(Rw + 1.0), Rw)                   # the mid-plane: every section holds it, edge to edge
    assert len(mid) == 1 and area(mid[0]) > 0.0                                                    # one polygon, counter-clockwise like the band
    vs = sorted({v for _, v in mid[0]})
    assert vs[0] == pytest.approx(-(Rw + 1.0)) and vs[-1] == pytest.approx(Rw) and max(np.diff(vs)) <= clevis.FILL_STATION_MM + 1e-9
    us = [u for u, _ in mid[0]]
    assert min(us) < -fr["to_le_mm"] and max(us) > fr["to_te_mm"] - 1.0                             # both ends reach an edge: carried past it
    thin = clevis.fill_regions(d, spec, fr, scale_of, -(slot + 0.8), -(slot + 0.8), -(Rw + 1.0), Rw)
    assert thin and all(area(p) > 0.0 for p in thin) and sum(map(area, thin)) < area(mid[0])       # a cheek's own region is a part of it
    assert clevis.fill_regions(d, spec, fr, scale_of, -50.0, -50.0, -(Rw + 1.0), Rw) == []          # no section holds a height outside the blade


def test_a_fill_region_never_bridges_two_stretches(spec, monkeypatch):
    """A station's longest stretch can lie on the other side of the chord from the one before it: joining the two by a straight
    line would keep a fill over the gap between them, where the section does not hold it."""
    d = clevis.reference_design(ROOT)

    def section(_d, radius, _chord, _scale):                           # a lens 40 wide; its upper skin is high over one half only
        v = radius - spec.hinge_radius_mm
        u = np.linspace(20.0, -20.0, 81)
        high = (u < -2.0) if v < 1.0 else (u > 2.0)                    # the stretch jumps to the other half between two stations
        up = np.where(high, 3.0, 0.5)
        return np.concatenate([np.column_stack([u, np.full_like(u, radius), up]), np.column_stack([u[::-1], np.full_like(u, radius), np.full_like(u, -3.0)])])
    monkeypatch.setattr(clevis, "scaled_section", section)
    fr = {"P": np.array([0.0, spec.hinge_radius_mm, 0.0]), "e1": np.array([1.0, 0.0, 0.0]), "n": np.array([0.0, 0.0, 1.0])}
    polys = clevis.fill_regions(d, spec, fr, lambda r: 1.0, -1.0, 2.0, -6.0, 6.0)
    assert len(polys) == 2                                             # one per side, none across
    left, right = sorted(polys, key=lambda p: min(u for u, _ in p))
    assert max(u for u, _ in left) < -1.0 and max(v for _, v in left) < 1.0 and min(u for u, _ in right) > 1.0 and min(v for _, v in right) > 1.0


def test_a_sweep_free_region_holds_only_points_that_never_pass_a_cheek():
    """A fill that is raised to the skin turns with the outer blade: it may stand only where its whole arc about the pin clears
    every cheek. The region is read on a polar grid; here it is checked point by point against the same polygons."""
    cheek = [[(-12.0, -20.0), (6.0, -20.0), (6.0, 20.0), (-12.0, 20.0)]]                       # a band around the pin, its far edge at u = 6
    gap, travel, r_out = clevis.FILL_SWEEP_GAP_MM, 100.0, 30.0
    regions = clevis.sweep_free_regions(cheek, 1, travel, r_out)
    assert regions and all(0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) > 0.0 for p in regions)   # counter-clockwise
    rng = np.random.default_rng(3)
    r, a = rng.uniform(1.0, r_out - 0.6, 4000), rng.uniform(0.0, 2.0 * math.pi, 4000)
    x, y = r * np.cos(a), r * np.sin(a)
    free = clevis._in_polygons(x, y, regions)
    assert 50 < free.sum() < 3900                                                            # some points are free, most are not
    worst = np.zeros(len(r), dtype=bool)                                                     # does the point ever enter the cheek on its arc
    for th in np.radians(np.arange(0.0, travel + 0.01, 0.25)):
        worst |= clevis._in_polygons(r * np.cos(a + th), r * np.sin(a + th), cheek)
    assert not (free & worst).any()                                                          # no free point passes through the cheek
    # and the gap holds: a free point's arc stays outside the cheek grown by nine tenths of the gap (the grid's own step is the rest)
    grown = [[(-12.0 - 0.9 * gap, -20.0 - 0.9 * gap), (6.0 + 0.9 * gap, -20.0 - 0.9 * gap), (6.0 + 0.9 * gap, 20.0 + 0.9 * gap), (-12.0 - 0.9 * gap, 20.0 + 0.9 * gap)]]
    close = np.zeros(len(r), dtype=bool)
    for th in np.radians(np.arange(0.0, travel + 0.01, 0.25)):
        close |= clevis._in_polygons(r * np.cos(a + th), r * np.sin(a + th), grown)
    assert not (free & close).any()
    # the fold's sense matters: turned the other way the same points are not the free ones
    other = clevis._in_polygons(x, y, clevis.sweep_free_regions(cheek, -1, travel, r_out))
    assert (free != other).any()
    assert clevis.sweep_free_regions([[(-40.0, -40.0), (40.0, -40.0), (40.0, 40.0), (-40.0, 40.0)]], 1, travel, r_out) == []   # a cheek over everything: nothing


def test_each_cheek_is_kept_where_its_own_thickness_suffices_and_the_tongue_fills_the_slot_where_a_cheek_is_missing(spec):
    """Inside the wall circle the issued joint keeps a cheek only where *both* cheeks are thick enough; beside that band the
    blade is open through its thickness. cheek_fill keeps each cheek where it alone is thick enough: fixed material outside
    the slot. tongue_fill fills the tongue's layer there: material that turns with the outer blade inside the slot."""
    b3d = pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    base = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    cheeks = clevis.build(d, replace(spec, name="CT4-cf", cheek_fill_mm=0.8), stub_mm=clevis.SPECIMEN_STUB_MM)
    both = clevis.build(d, replace(spec, name="CT4-cf-tf", cheek_fill_mm=0.8, tongue_fill_mm=0.8), stub_mm=clevis.SPECIMEN_STUB_MM)
    vol = clevis.volume
    disc, box, _ = clevis._local(b3d)
    g = lambda shape: clevis._w(shape).Moved(base["meta"]["location"].wrapped)                    # noqa: E731
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm
    Rw, Rt = spec.wall_radius_mm, spec.lap_radius_mm
    # cheek fill: the inner body only gains, the outer one is the issued one, and what is gained lies outside the slot, inside the wall circle
    more = clevis._bool("-", cheeks["inner"], base["inner"])
    assert vol(more) > 20.0 and vol(clevis._bool("-", base["inner"], cheeks["inner"])) == pytest.approx(0.0, abs=0.02)
    assert vol(cheeks["outer"]) == pytest.approx(vol(base["outer"]), abs=0.01)
    assert vol(clevis._bool("&", more, g(disc(400.0, -slot, slot)))) == pytest.approx(0.0, abs=0.02)        # nothing in the slot's layer
    assert vol(clevis._bool("&", more, g(disc(Rw, -50.0, 50.0)))) == pytest.approx(vol(more), abs=0.05)     # all of it inside the wall circle
    # and it is thick: just under 0.8 mm beyond the slot's faces the gain still has the plan area it has at them (but for the
    # rim along a blade edge that a fill reaching the edge keeps: the section's own corner, a fraction of a millimetre wide)
    area = lambda w0: sum(vol(clevis._bool("&", more, g(disc(400.0, *sorted((sg * w0, sg * (w0 + 0.01))))))) for sg in (1.0, -1.0)) / 0.01   # noqa: E731
    assert area(slot + 0.78) > 0.90 * area(slot + 0.01) > 20.0
    assert {k: both["meta"]["fill"][k] for k in ("cheek_fill_mm", "tongue_fill_mm")} == {"cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8} and base["meta"]["fill"] is None
    assert cheeks["meta"]["fill"]["tongue_arms"] == 0 and both["meta"]["fill"]["kept_to_an_edge_within_mm"] == clevis.FILL_EDGE_MM
    assert len(b3d.Compound(clevis._w(both["outer"])).solids()) == len(b3d.Compound(clevis._w(both["inner"])).solids()) == 1    # every piece of a fill is joined
    # tongue fill: the outer body gains inside the tongue's layer, inboard of the split, inside the lap radius; the inner body is the cheek-filled one
    lobe = clevis._bool("-", both["outer"], cheeks["outer"])
    assert vol(lobe) > 10.0 and vol(clevis._bool("-", cheeks["outer"], both["outer"])) == pytest.approx(0.0, abs=0.02)
    assert vol(both["inner"]) == pytest.approx(vol(cheeks["inner"]), abs=0.01)
    layer = g(clevis._bool("&", disc(Rt + 0.01, -0.5 * spec.tongue_mm - 0.001, 0.5 * spec.tongue_mm + 0.001), box(-400.0, 400.0, -400.0, 0.0, -400.0, 400.0)))
    assert vol(clevis._bool("&", lobe, layer)) == pytest.approx(vol(lobe), abs=0.05)
    # the fold is as free as before: no common volume on the way, centred and with the pin's float, and the same travel
    common = lambda j, deg, v=None: vol(clevis._bool("&", j["inner"], clevis.outer_at(j, j["spec"].fold * deg) if v is None                    # noqa: E731
                                                     else clevis.outer_at(j, j["spec"].fold * deg).translate(tuple(float(x) for x in v))))
    t0 = clevis.fold_plan(d, spec)["first_contact_deg"]
    fr = both["meta"]["frame"]
    e1, e2 = (np.array(fr[k], dtype=float) for k in ("e1", "e2"))
    for deg in (0.25 * t0, 0.5 * t0, 0.75 * t0, t0 - 1.5):
        assert common(both, deg) == pytest.approx(0.0, abs=1e-6), deg
        for k in range(0, 8, 2):
            assert common(both, deg, 0.19 * (math.cos(0.25 * math.pi * k) * e1 + math.sin(0.25 * math.pi * k) * e2)) == pytest.approx(0.0, abs=1e-6), (deg, k)
    # nor does the play that the faces allow find it: rocked about either axis to nine tenths of the axial gap at the tail's end (the
    # tongue's farthest point between the cheeks: at the wall radius' angle the issued tail already meets its pocket's roof), and
    # moved along the pin by nine tenths of the gap. The fills end inside the radii the tongue's layer already had
    rock = 0.9 * math.degrees(spec.axial_gap_mm / (Rt + spec.tail_reach_mm))
    # a quarter of a degree off the open stop, as the played check does: seated on it, a rigid tilt turns the tail's flank into
    # the wall it rests on (two coincident faces), with or without a fill
    for deg in (0.25, 0.5 * t0):
        for pose in (dict(tilt=(rock, 0.0)), dict(tilt=(-rock, 0.0)), dict(tilt=(0.0, rock)), dict(tilt=(0.0, -rock)),
                     dict(shift_w_mm=0.9 * spec.axial_gap_mm), dict(shift_w_mm=-0.9 * spec.axial_gap_mm)):
            moved = clevis.outer_at(both, spec.fold * deg, shape=clevis.outer_played(both, **pose))
            assert vol(clevis._bool("&", both["inner"], moved)) == pytest.approx(0.0, abs=1e-6), (deg, pose)
    assert common(both, t0 + 1.5) > 1e-3 and common(base, t0 + 1.5) > 1e-3                           # and it ends where the issued one does
    assert common(both, 0.0) == pytest.approx(0.0, abs=1e-6)                                         # deployed: on the stop, not in it



def test_a_flush_tongue_fill_takes_the_pockets_ring_and_reaches_the_skin_without_meeting_a_cheek_on_the_way(spec):
    """With the plain tongue fill a recess stays over it wherever a cheek is missing: the fill ends at the tongue's own face. Flush,
    it also fills the pocket's ring beside the tail and stands up to the skin where no cheek lies over its path."""
    b3d = pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    plain = clevis.build(d, replace(spec, name="CT4-cf-tf", cheek_fill_mm=0.8, tongue_fill_mm=0.8), stub_mm=clevis.SPECIMEN_STUB_MM)
    flush = clevis.build(d, replace(spec, name="CT4-cf-tf-fl", cheek_fill_mm=0.8, tongue_fill_mm=0.8, tongue_fill_flush=True), stub_mm=clevis.SPECIMEN_STUB_MM)
    vol = clevis.volume
    disc, box, _ = clevis._local(b3d)
    g = lambda shape: clevis._w(shape).Moved(plain["meta"]["location"].wrapped)                   # noqa: E731
    Rt, tt = spec.lap_radius_mm, spec.tongue_mm
    more = clevis._bool("-", flush["outer"], plain["outer"])
    assert vol(more) > 1.0 and vol(clevis._bool("-", plain["outer"], flush["outer"])) == pytest.approx(0.0, abs=0.02)   # the outer body only gains
    assert vol(flush["inner"]) == pytest.approx(vol(plain["inner"]), abs=0.01)                    # the inner body is the same one
    assert flush["meta"]["fill"]["tongue_fill_flush"] is True and plain["meta"]["fill"]["tongue_fill_flush"] is False
    assert len(b3d.Compound(clevis._w(flush["outer"])).solids()) == 1
    # what is gained lies inboard of the split, and it is outside the plain fill's own room: beyond the lap radius (the ring) or
    # outside the tongue's layer (raised to a skin)
    inboard = g(box(-400.0, 400.0, -400.0, 0.0, -400.0, 400.0))
    assert vol(clevis._bool("&", more, inboard)) == pytest.approx(vol(more), abs=0.05)
    room = g(disc(Rt, -0.5 * tt, 0.5 * tt))
    assert vol(clevis._bool("-", more, room)) > 0.9 * vol(more)
    assert vol(clevis._bool("&", more, g(disc(Rt + spec.tail_reach_mm + 0.01, -50.0, 50.0)))) == pytest.approx(vol(more), abs=0.05)   # nothing past the tail's radius
    # and the fold is as free as with the plain fill: centred, with the pin's float, rocked and moved along the pin; the same travel
    t0 = clevis.fold_plan(d, spec)["first_contact_deg"]
    fr = flush["meta"]["frame"]
    e1, e2 = (np.array(fr[k], dtype=float) for k in ("e1", "e2"))
    hit = lambda moved: vol(clevis._bool("&", flush["inner"], moved))                             # noqa: E731
    rock = 0.9 * math.degrees(spec.axial_gap_mm / (Rt + spec.tail_reach_mm))
    for deg in (0.25, 0.25 * t0, 0.5 * t0, 0.75 * t0, t0 - 1.5):
        turned = clevis.outer_at(flush, spec.fold * deg)
        assert hit(turned) == pytest.approx(0.0, abs=1e-6), deg
        for k in range(0, 8, 2) if deg > 1.0 else ():              # a quarter of a degree off the open stop the float pushes the tail into it
            v = 0.19 * (math.cos(0.25 * math.pi * k) * e1 + math.sin(0.25 * math.pi * k) * e2)
            assert hit(turned.translate(tuple(float(x) for x in v))) == pytest.approx(0.0, abs=1e-6), (deg, k)
        for pose in (dict(tilt=(rock, 0.0)), dict(tilt=(-rock, 0.0)), dict(tilt=(0.0, rock)), dict(tilt=(0.0, -rock)),
                     dict(shift_w_mm=0.9 * spec.axial_gap_mm), dict(shift_w_mm=-0.9 * spec.axial_gap_mm)):
            assert hit(clevis.outer_at(flush, spec.fold * deg, shape=clevis.outer_played(flush, **pose))) == pytest.approx(0.0, abs=1e-6), (deg, pose)
    assert hit(clevis.outer_at(flush, spec.fold * (t0 + 1.5))) > 1e-3 and vol(clevis._bool("&", plain["inner"], clevis.outer_at(plain, spec.fold * (t0 + 1.5)))) > 1e-3


def test_the_whole_blade_builds_with_both_fills(spec):
    """The short joint built and the whole inner blade did not: the first fill was cut by prisms over the loft's own section, whose
    wall followed the nose's skin. The outline is now read on the sections (planar walls); the rotor's bodies are valid solids."""
    pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    base = clevis.build(d, spec)
    both = clevis.build(d, replace(spec, name="CT4-cf-tf-fl", cheek_fill_mm=0.8, tongue_fill_mm=0.8, tongue_fill_flush=True))
    assert both["inner"].is_valid and both["outer"].is_valid                       # build() itself refuses an invalid solid
    assert clevis.volume(both["inner"]) > clevis.volume(base["inner"]) + 20.0 and clevis.volume(both["outer"]) > clevis.volume(base["outer"]) + 10.0
