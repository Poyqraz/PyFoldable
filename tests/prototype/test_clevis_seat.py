"""The flat seats of the pin's head and retainer on a blended knuckle: identity, a whole ring, no thinner cheek."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from pyfoldable.prototype import clevis

ROOT = Path(__file__).resolve().parents[2]
CT4 = ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen/spec.json"


@pytest.fixture(scope="module")
def spec():
    return clevis.ClevisSpec(**json.loads(CT4.read_text(encoding="utf-8"))["clevis"])


def test_the_issued_seats_are_not_part_of_the_identity_and_a_changed_seat_is(spec):
    d = clevis.reference_design(ROOT)
    issued = clevis.identity(d, spec)
    assert issued.startswith("3294b58688e6")                                    # the issued CT4 joint, unchanged by the new fields
    assert spec.seat_radius_mm == clevis.SEAT_RADIUS_MM and not spec.seat_land
    assert len({issued, clevis.identity(d, replace(spec, seat_radius_mm=6.5)), clevis.identity(d, replace(spec, seat_land=True)),
                clevis.identity(d, replace(spec, seat_radius_mm=6.5, seat_land=True))}) == 4
    assert any("seat_radius_mm" in e for e in clevis.validate(d, replace(spec, seat_radius_mm=0.5 * spec.hole_diameter_mm + 0.1)))
    assert any("seat_radius_mm" in e for e in clevis.validate(d, replace(spec, seat_radius_mm=float("nan"))))


@pytest.fixture(scope="module")
def joints(spec):
    pytest.importorskip("build123d")
    d = clevis.reference_design(ROOT)
    return {"issued": clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM),
            "land": clevis.build(d, replace(spec, name="CT4-s", seat_radius_mm=spec.seat_radius_mm + 1.5, seat_land=True), stub_mm=clevis.SPECIMEN_STUB_MM)}


def test_an_element_wider_than_the_issued_spot_face_does_not_reach_its_seat_and_the_land_gives_it_a_whole_ring(joints, spec):
    wide = spec.seat_radius_mm + 1.0                                            # a head 1 mm wider in radius than the issued spot face
    before, after = clevis.seat_support(joints["issued"], wide), clevis.seat_support(joints["land"], wide)
    for side in ("plus_w", "minus_w"):
        b, a = before[side], after[side]
        assert a["ring_mm2"] == pytest.approx(b["ring_mm2"], rel=1e-6)
        assert a["supported_share"] > 0.995 and a["proud_inside_ring_mm3"] < 1e-3      # a whole flat ring, nothing standing in it
        # the issued seat: either skin standing inside the ring (the element lands on that) or part of the ring unsupported
        assert b["proud_inside_ring_mm3"] > 0.05 or b["supported_share"] < 0.95, (side, b)
        # no cheek under the ring got thinner than it was, and none is thinner than the nominal cheek
        assert a["mean_cheek_thinnest_wedge_mm"] >= min(b["mean_cheek_thinnest_wedge_mm"], spec.cheek_mm) - 0.02
        assert a["mean_cheek_thinnest_wedge_mm"] == pytest.approx(spec.cheek_mm, abs=0.03)
    assert joints["land"]["meta"]["seat"] == {"radius_mm": spec.seat_radius_mm + 1.5, "land": True, "cove_mm": clevis.SEAT_COVE_MM}
    assert joints["issued"]["meta"]["seat"] == {"radius_mm": clevis.SEAT_RADIUS_MM, "land": False}


def test_the_ring_stays_whole_when_the_pin_sits_off_centre_in_its_clearance(joints, spec):
    wide, off = spec.seat_radius_mm + 1.0, 0.5 * spec.hole_clearance_mm
    for uv in ((off, 0.0), (-off, 0.0), (0.0, off), (0.0, -off)):
        got = clevis.seat_support(joints["land"], wide, offset_uv_mm=uv)
        assert min(got[s]["supported_share"] for s in ("plus_w", "minus_w")) > 0.995
        assert max(got[s]["proud_inside_ring_mm3"] for s in ("plus_w", "minus_w")) < 1e-3


def test_the_metal_pivot_stack_lies_on_the_knuckle_faces_with_its_play_and_the_model_gets_the_same_sizes(spec):
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis_kit
    joint, T = {"spec": spec, "meta": {"location": b3d.Location()}}, spec.thickness_mm
    hw, ret = clevis_kit.PIVOT_HARDWARE["S5"], clevis_kit.pivot_retention("S5")
    for play, shift in ((None, 0.0), (0.35, 0.0), (0.35, -0.35)):
        gap = hw["sleeve"]["length_over_knuckle_mm"]["nominal"] if play is None else play
        z = {k: (v.bounding_box().min.Z, v.bounding_box().max.Z) for k, v in clevis_kit.pivot_solids(joint, "S5", play_mm=play, shift_mm=shift).items()}
        assert z["sleeve"] == pytest.approx((-0.5 * T + shift, 0.5 * T + gap + shift), abs=1e-6)       # the sleeve is longer than the knuckle by the play
        assert z["washer_head"][1] == pytest.approx(z["sleeve"][0]) and z["washer_nut"][0] == pytest.approx(z["sleeve"][1])   # washers on its ends
        assert z["screw_head"][1] == pytest.approx(z["washer_head"][0]) and z["nut"][0] == pytest.approx(z["washer_nut"][1])
        # the two bearing faces are apart by the knuckle and the play, wherever the pin sits in it
        assert z["washer_nut"][0] - z["washer_head"][1] == pytest.approx(T + gap)
    assert ret["head"]["diameter_mm"] == ret["clip"]["outer_diameter_mm"] == hw["washer"]["outer_diameter_mm"]
    assert (ret["axial_gap_mm"], ret["axial_gap_max_mm"]) == (0.15, 0.35) and "clamped" in ret["interface"]
    assert "not modelled" in clevis_kit.pivot_retention("H12")["interface"]                     # a ring in a groove stays an open connection
    ring = clevis_kit.pivot_solids(joint, "H12")["ring"].bounding_box()
    assert ring.min.Z == pytest.approx(0.5 * T + 0.15) and ring.size.X == pytest.approx(12.0, abs=1e-6)


def test_the_pocket_of_a_seat_with_a_land_has_no_wall_at_the_foot_of_the_ring(joints, spec):
    """Just outside the ring, cheek material may stand above the knuckle plane only under the cove: a thin shell 0.1 mm wide at the
    ring's edge may hold material up to the cove's height there (0.005 mm), not a wall."""
    b3d = pytest.importorskip("build123d")
    sr, T = spec.seat_radius_mm + 1.5, spec.thickness_mm
    loc, rho = joints["land"]["meta"]["location"], clevis.SEAT_COVE_MM
    for sg in (1.0, -1.0):
        for dr, tol in ((0.1, 0.01), (0.5, 0.01)):
            height = rho - (rho ** 2 - dr ** 2) ** 0.5                         # the cove's height at this distance from the ring
            z0 = sg * (0.5 * T + height + tol) if sg > 0 else sg * (0.5 * T + height + tol) - 3.0
            shell = b3d.Pos(0.0, 0.0, z0) * (b3d.Solid.make_cylinder(sr + dr, 3.0) - b3d.Solid.make_cylinder(sr, 3.0))
            above = clevis.volume(clevis._bool("&", joints["land"]["inner"], clevis._w(shell).Moved(loc.wrapped)))
            assert above < 1e-3, (sg, dr, above)                               # nothing stands above the cove
    # the issued spot face does have a wall there: the same shell holds material right at the ring's edge
    sr0 = spec.seat_radius_mm
    shell = b3d.Pos(0.0, 0.0, 0.5 * T + 0.02) * (b3d.Solid.make_cylinder(sr0 + 0.1, 3.0) - b3d.Solid.make_cylinder(sr0, 3.0))
    wall = clevis.volume(clevis._bool("&", joints["issued"]["inner"], clevis._w(shell).Moved(loc.wrapped)))
    shell = b3d.Pos(0.0, 0.0, -0.5 * T - 3.02) * (b3d.Solid.make_cylinder(sr0 + 0.1, 3.0) - b3d.Solid.make_cylinder(sr0, 3.0))
    wall += clevis.volume(clevis._bool("&", joints["issued"]["inner"], clevis._w(shell).Moved(loc.wrapped)))
    assert wall > 0.05


def test_the_land_changes_the_clevis_only(joints):
    assert clevis.volume(joints["land"]["outer"]) == pytest.approx(clevis.volume(joints["issued"]["outer"]), abs=1e-3)
    assert abs(clevis.volume(joints["land"]["inner"]) - clevis.volume(joints["issued"]["inner"])) > 0.5
