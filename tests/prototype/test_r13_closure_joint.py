"""The R13 closure's joint work (``reports/prototype_13in_20261118/r13_closure_20261210``): the pivot stack in its installed
orientation. The record's own numbers need the private blade and are not regenerated here."""
import pytest


def _z(parts):
    return {k: (v.bounding_box().min.Z, v.bounding_box().max.Z) for k, v in parts.items()}


def test_s3c_turned_over_puts_the_head_on_plus_w_and_the_nut_on_minus_w_with_the_same_sizes():
    """The operator note installs S3C turned over from the drawn stack: head on the suction side (+w), nut on the pressure side (-w).
    ``turned_over`` mirrors the drawn stack about the knuckle's mid-plane, so (play, shift) name the same physical states; the default
    stays the drawn stack (head at -w), which the issued records were made with."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    joint, T = {"spec": spec, "meta": {"location": b3d.Location()}}, spec.thickness_mm
    for play, shift in ((None, 0.0), (0.15, -0.15), (0.35, -0.35)):
        drawn = clevis_kit.pivot_solids(joint, "S3C", play, shift)
        assert _z(clevis_kit.pivot_solids(joint, "S3C", play, shift, turned_over=False)) == _z(drawn)
        turned = clevis_kit.pivot_solids(joint, "S3C", play, shift, turned_over=True)
        assert set(turned) == set(drawn)
        for k, (lo, hi) in _z(drawn).items():
            assert _z(turned)[k] == pytest.approx((-hi, -lo), abs=1e-9)
            assert turned[k].volume == pytest.approx(drawn[k].volume, rel=1e-9)
            bt, bd = turned[k].bounding_box(), drawn[k].bounding_box()
            assert (bt.max.X - bt.min.X, bt.max.Y - bt.min.Y) == pytest.approx((bd.max.X - bd.min.X, bd.max.Y - bd.min.Y), abs=1e-9)
    z = _z(clevis_kit.pivot_solids(joint, "S3C", turned_over=True))
    # shift 0: the head's washer on its seat, now the +w knuckle face; the 1.3 mm head beyond it, the 1.8 mm nut beyond the play at -w
    assert z["washer_head"] == pytest.approx((0.5 * T, 0.5 * T + 0.5))
    assert z["screw_head"] == pytest.approx((0.5 * T + 0.5, 0.5 * T + 0.5 + 1.3))
    assert z["nut"] == pytest.approx((-(0.5 * T + 0.15 + 0.5 + 1.8), -(0.5 * T + 0.15 + 0.5)))
    assert z["sleeve"] == pytest.approx((-(0.5 * T + 0.15), 0.5 * T))


@pytest.mark.parametrize("name", ["S3C", "S5C", "H12", "T4C"])
def test_turned_over_mirrors_every_stack_about_the_knuckle_mid_plane_in_a_placed_joint(name):
    """Every hardware kind is placed by the same helper: on a joint moved and turned in the blade frame, each part turned over is
    the drawn part mirrored about the knuckle's mid-plane (read back in the joint's own frame)."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    loc = b3d.Location((7.0, 99.0, 2.0), (0.3, 0.2, 1.0), 25.0)
    joint = {"spec": spec, "meta": {"location": loc}}
    back = lambda s: loc.inverse() * s                                  # noqa: E731
    drawn, turned = (clevis_kit.pivot_solids(joint, name, None, -0.1, turned_over=t) for t in (False, True))
    assert set(turned) == set(drawn)
    for k in drawn:
        bd, bt = back(drawn[k]).bounding_box(), back(turned[k]).bounding_box()
        assert (bt.min.Z, bt.max.Z) == pytest.approx((-bd.max.Z, -bd.min.Z), abs=1e-6)
        assert (bt.min.X, bt.max.X, bt.min.Y, bt.max.Y) == pytest.approx((bd.min.X, bd.max.X, bd.min.Y, bd.max.Y), abs=1e-6)
