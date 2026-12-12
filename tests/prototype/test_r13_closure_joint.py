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


def test_s3c_real_parts_are_hollow_hexagonal_and_full_length_and_lie_inside_their_envelopes_but_the_screw_end():
    """``pivot_parts``: the sleeve and washers are bored, the nut is a hexagon, the screw has its socket and its full shank. Each
    lies inside its ``pivot_solids`` envelope, except the screw's end beyond the nut face (the envelope drew no shank there), and
    no two real parts overlap (screw and nut touch on the drawn major diameter: the thread is computed, not drawn)."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    joint, T = {"spec": spec, "meta": {"location": b3d.Location()}}, spec.thickness_mm
    hw = clevis_kit.PIVOT_HARDWARE["S3C"]
    real, env = clevis_kit.pivot_parts(joint, "S3C", turned_over=True), clevis_kit.pivot_solids(joint, "S3C", turned_over=True)
    assert set(real) == {"sleeve", "washer_head", "washer_nut", "screw", "nut"}
    L = T + 0.15
    assert real["sleeve"].volume == pytest.approx(0.25 * 3.141592653589793 * (4.5 ** 2 - 3.2 ** 2) * L, rel=1e-6)
    assert real["washer_nut"].volume == pytest.approx(0.25 * 3.141592653589793 * (7.0 ** 2 - 3.2 ** 2) * 0.5, rel=1e-6)
    nut = real["nut"].bounding_box()                                    # a hexagon, flats across x: 5.5 one way, 2 x 5.5 / sqrt(3) the other
    assert sorted([nut.max.X - nut.min.X, nut.max.Y - nut.min.Y]) == pytest.approx(sorted([5.5, 11.0 / 3 ** 0.5]), abs=1e-6)
    head_cylinder = 0.25 * 3.141592653589793 * 6.0 ** 2 * 1.3
    shank_cylinder = 0.25 * 3.141592653589793 * 3.0 ** 2 * hw["screw"]["length_mm"]
    assert real["screw"].volume < head_cylinder + shank_cylinder                    # the socket and the end's chamfer are cut
    sb = real["screw"].bounding_box()
    assert sb.max.Z - sb.min.Z == pytest.approx(1.3 + hw["screw"]["length_mm"], abs=1e-6)      # head on +w, the end at -w
    nut_face = -(0.5 * T + 0.15 + 0.5 + 1.8)
    assert sb.min.Z == pytest.approx(0.5 * T + 0.5 - hw["screw"]["length_mm"], abs=1e-6) and sb.min.Z < nut_face
    union = None
    for s in env.values():
        union = s if union is None else union.fuse(s)
    beyond = b3d.Pos(0, 0, nut_face - 5.0) * b3d.Box(20, 20, 10)       # everything past the nut's outer face
    for k, s in real.items():
        outside = s.cut(union)
        out_vol = outside.volume if outside.solids() else 0.0
        if k == "screw":                                               # only its end, past the nut face
            assert out_vol == pytest.approx(s.intersect(beyond).volume, rel=1e-6, abs=1e-9) and out_vol > 0.0
        else:
            assert out_vol < 1e-9, (k, out_vol)
    names = sorted(real)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            common = real[a].intersect(real[b])                      # None when nothing is common
            assert (common.volume if common is not None and common.solids() else 0.0) < 1e-9, (a, b)


def test_the_s3c_stack_states_protrusion_engagement_and_the_cheeks_play_and_the_drawn_screw_matches_it():
    """``pivot_stack``: washer, sleeve (knuckle plus play), washer and nut clamped by the screw; the cheeks only see the play. The
    drawn screw's end lies exactly the nominal protrusion beyond the nut, and the extreme rows bound the nominal one."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    T = spec.thickness_mm
    st = clevis_kit.pivot_stack("S3C", T)
    n = st["nominal"]
    assert n["clamped_stack_mm"] == pytest.approx(0.5 + T + 0.15 + 0.5 + 1.8)
    assert n["protrusion_mm"] == pytest.approx(8.0 - n["clamped_stack_mm"])
    assert n["cheek_axial_play_mm"] == pytest.approx(0.15) and st["cheek_axial_play_mm"] == pytest.approx({"least": 0.15, "most": 0.35})
    assert st["least_protrusion"]["protrusion_mm"] <= n["protrusion_mm"] <= st["most_protrusion"]["protrusion_mm"]
    assert 0.0 < st["least_protrusion"]["full_thread_in_nut_mm"] <= n["full_thread_in_nut_mm"] <= 1.8
    assert st["clamp_path"] == ["screw head", "washer", "sleeve", "washer", "nut"]
    # the longest play the sleeve may be cut to with the end still flush when washers and nut are thickest and the screw shortest:
    # the least-protrusion row's play less its shortfall; below the analysed largest play, above the nominal one
    lp = st["least_protrusion"]
    assert st["longest_play_with_the_end_flush_mm"] == pytest.approx(lp["cheek_axial_play_mm"] + lp["protrusion_mm"])
    assert 0.15 < st["longest_play_with_the_end_flush_mm"] < 0.35
    # the same limit as a sleeve length, whatever the knuckle measures; the operator's cut limits lie within both
    assert st["longest_sleeve_with_the_end_flush_mm"] == pytest.approx(st["longest_play_with_the_end_flush_mm"] + T)
    assert clevis_kit.pivot_stack("S3C", T + 0.2)["longest_sleeve_with_the_end_flush_mm"] == pytest.approx(st["longest_sleeve_with_the_end_flush_mm"])
    cut = clevis_kit.PIVOT_HARDWARE["S3C"]["sleeve"]["cut_limit_mm"]
    assert 0.15 <= cut["over_knuckle"] <= st["longest_play_with_the_end_flush_mm"]
    assert cut["sleeve_length"] <= st["longest_sleeve_with_the_end_flush_mm"]
    joint = {"spec": spec, "meta": {"location": b3d.Location()}}
    sb = clevis_kit.pivot_parts(joint, "S3C", turned_over=True)["screw"].bounding_box()
    assert -(0.5 * T + 0.15 + 0.5 + 1.8) - sb.min.Z == pytest.approx(n["protrusion_mm"], abs=1e-6)


@pytest.mark.parametrize("turned", [False, True])
def test_s3c_real_parts_follow_the_joints_place_play_shift_and_turn_like_their_envelopes(turned):
    """On a joint moved and turned in the blade frame, with the largest play and a shift: each real part is the part drawn at the
    identity location moved by the joint's location, and lies inside its placed envelope but the screw's end."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    loc = b3d.Location((7.0, 99.0, 2.0), (0.3, 0.2, 1.0), 25.0)
    placed, ident = ({"spec": spec, "meta": {"location": x}} for x in (loc, b3d.Location()))
    real = clevis_kit.pivot_parts(placed, "S3C", 0.35, -0.2, turned_over=turned)
    drawn = clevis_kit.pivot_parts(ident, "S3C", 0.35, -0.2, turned_over=turned)
    union = None
    for s in clevis_kit.pivot_solids(placed, "S3C", 0.35, -0.2, turned_over=turned).values():
        union = s if union is None else union.fuse(s)

    def vol(s):
        return s.volume if s is not None and s.solids() else 0.0
    for k, s in real.items():
        back = loc.inverse() * s
        assert vol(back.cut(drawn[k])) < 1e-6 and vol(drawn[k].cut(back)) < 1e-6, k
        assert (vol(s.cut(union)) > 1e-9) == (k == "screw"), k      # a kernel sliver on a shared face is not a part outside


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
