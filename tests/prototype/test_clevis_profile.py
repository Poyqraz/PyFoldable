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
