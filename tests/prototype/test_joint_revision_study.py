"""The joint revision study (``reports/prototype_13in_20261118/joint_revision_study_20261209``): its stack rule on values that
can be checked by hand, the sense of its lean, the shape of its public record, and the pivot proposal's sizes. The study is an
analysis of sections, not a design; its numbers need the private blade and are not regenerated here."""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "reports/prototype_13in_20261118/joint_revision_study_20261209"


@pytest.fixture()
def slot_fit(monkeypatch):
    monkeypatch.syspath_prepend(str(RECORD / "tools"))
    import slot_fit
    return slot_fit


def test_the_stack_rule_closes_a_side_by_its_cheek_and_measures_the_recess_to_the_first_printed_material(slot_fit):
    # tongue 2.0 mm with 0.25 mm clearance: the slot's faces at +-1.25. A cheek is kept alone from 0.8 mm, with the other one from 0.4
    up = np.array([2.10, 1.70, 1.70, 0.50, 2.10, -1.10])
    lo = np.array([-2.10, -1.70, -1.40, -2.10, -0.90, -1.50])
    c_up, c_lo, tongue, through, dep_s, dep_p = slot_fit.stack(up, lo, 0.0, 1.0, 0.25, 0.4)
    # 0: both cheeks 0.85. 1: both 0.45 (kept together). 2: 0.45 and 0.15: neither; the tongue's faces show, 0.7 and 0.4 below the skins.
    # 3: the upper skin cuts the tongue (flush), the lower cheek 0.85. 4: the upper cheek 0.85, the lower skin cuts the tongue (flush).
    # 5: both skins below the tongue's layer and 0.25 of cheek: nothing printed, a through path of the local thickness
    assert c_up.tolist() == [True, True, False, False, True, False] and c_lo.tolist() == [True, True, False, True, False, False]
    assert tongue.tolist() == [True] * 5 + [False] and through.tolist() == [False] * 5 + [True]
    assert np.allclose(dep_s, [0.0, 0.0, 0.7, 0.0, 0.0, 0.4]) and np.allclose(dep_p, [0.0, 0.0, 0.4, 0.0, 0.0, 0.4])
    # a slot that does not follow a thinned tongue leaves the clearance wider: the recess over the tongue grows by what was taken off it
    *_, s_thin, _ = slot_fit.stack(np.array([1.70]), np.array([-1.40]), 0.0, 0.6, 0.25, 0.4, ht_slot=1.0)
    assert np.allclose(s_thin, [1.1])


def test_a_lean_tips_the_trailing_side_toward_the_pressure_side_and_the_fade_gives_the_generators_profile_back(slot_fit):
    from pyfoldable.prototype import clevis
    d = clevis.reference_design(ROOT)
    spec = clevis.ClevisSpec(**json.loads((ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])
    fr, lean, low = clevis.frame(d, spec), slot_fit.frame_of(d, spec, lean_deg=3.0), slot_fit.frame_of(d, spec, offset=-0.4)
    # positive lean: the layer's trailing direction tips toward the pressure side (against n), and the pin with it; the span axis stays
    assert lean["e1"] @ fr["n"] == pytest.approx(-np.sin(np.radians(3.0))) and lean["n"] @ fr["e1"] == pytest.approx(np.sin(np.radians(3.0)))
    assert lean["e1"] @ lean["n"] == pytest.approx(0.0, abs=1e-12) and np.allclose(lean["e2"], fr["e2"]) and np.allclose(lean["P"], fr["P"])
    assert (low["P"] - fr["P"]) @ fr["n"] == pytest.approx(-0.4)                       # a negative offset: toward the pressure side
    # read on the sections: leaned that way, the upper skin stands higher over the layer behind the pin and lower ahead of it
    U, V, up, _, _ = slot_fit.skins(d, spec, fr, 8.0)
    _, _, up_l, _, _ = slot_fit.skins(d, spec, lean, 8.0)
    mid = np.argmin(np.abs(V[0]))
    aft, fore = np.argmin(np.abs(U[:, 0] - 6.0)), np.argmin(np.abs(U[:, 0] + 6.0))
    assert up_l[aft, mid] > up[aft, mid] + 0.2 and up_l[fore, mid] < up[fore, mid] - 0.2
    own = clevis.scaled_profile
    with slot_fit.fade(0.15):
        assert clevis.scaled_profile is not own
        held = clevis.scaled_profile(d, 40.0, 2.0)
    assert clevis.scaled_profile is own                                              # the generator's own function is back
    plain = own(d, 40.0, 2.0)
    n = len(plain) // 4                                                              # upper side, from the trailing edge: thicker where the fade was
    assert (held[1:n, 1] >= plain[1:n, 1] - 1e-12).all() and held[1:n, 1].max() - plain[1:n, 1].max() >= 0.0 and not np.allclose(held, plain)


def test_the_public_record_holds_shares_and_ratios_and_names_its_calibration():
    doc = json.loads((RECORD / "slot_fit.json").read_text(encoding="utf-8"))
    assert doc["physical_qualification"] is False and "no flow" in doc["method"]
    rows = {r["key"]: r for r in doc["variants"]}
    base = rows["base"]
    assert abs(base["outboard_half"]["recess_suction"] + base["outboard_half"]["recess_pressure"] - 1.0) < 2e-3      # the unit of every recess value
    assert abs(base["aft_outboard"]["recess_suction"] + base["fore_outboard"]["recess_suction"] - base["outboard_half"]["recess_suction"]) < 2e-3
    assert all(0.0 <= r[z][k] <= 1.0 for r in rows.values() for z in ("window", "aft_outboard", "aft_inboard", "fore_outboard", "fore_inboard")
               for k in ("suction_cheek", "pressure_cheek", "both_cheeks", "through"))
    # the one variant a flow case exists for is in the table and says so: the proxy is read against it, not instead of it
    assert "flow" in rows["whatif_fill04"] and rows["whatif_fill04"]["outboard_half"]["recess_pressure"] < 0.2 * base["outboard_half"]["recess_pressure"]
    assert doc["placement_search"]["least_suction_recess"] > 0.5 * doc["placement_search"]["base_suction_recess"]     # no placement closes the suction side
    # the README's recommendation and what it gives up, as the record holds them: both recesses fall and the leading strip regains its cheek,
    # while the trailing quadrant keeps less fixed cheek on the suction side
    rec = rows["lean_minus3"]
    assert rec["outboard_half"]["recess_suction"] < 0.8 * base["outboard_half"]["recess_suction"] and rec["outboard_half"]["recess_pressure"] < 0.1
    assert rec["fore_outboard"]["suction_cheek"] > base["fore_outboard"]["suction_cheek"] + 0.05
    assert rec["aft_outboard"]["suction_cheek"] < base["aft_outboard"]["suction_cheek"] - 0.05 and rec["section_thickness_at_the_pin_ratio"] < 1.001
    worse = rows["lean4"]                                                            # the other sense, the brief's first guess
    assert worse["outboard_half"]["recess_suction"] > 2.0 * base["outboard_half"]["recess_suction"]
    assert doc["free_fold_by_the_travel_law_deg"]["lap_radius_85_percent"] < doc["free_fold_by_the_travel_law_deg"]["issued_lap_radius"] - 20.0


def test_a_threaded_spacer_pivot_carries_a_low_head_on_both_faces_and_no_nut():
    """T4C, the study's proposal for the next specimen: the sleeve becomes a threaded spacer of the same outside diameter, so the printed
    bores and seats are the issued ones, and a short extra-low head screw holds a washer on each end. Sizes read on sources; nothing bought."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    hw, s5c = clevis_kit.PIVOT_HARDWARE["T4C"], clevis_kit.PIVOT_HARDWARE["S5C"]
    assert "nut" not in hw and all(hw[p]["source"].startswith("http") for p in ("sleeve", "washer", "screw"))
    assert (hw["sleeve"]["outer_diameter_mm"], hw["washer"]["outer_diameter_mm"], hw["seat_radius_mm"]) == (s5c["sleeve"]["outer_diameter_mm"], 12.0, 7.0)
    spec = clevis.ClevisSpec(tongue_mm=2.0, cheek_mm=1.8, pin_diameter_mm=8.0)
    joint, T = {"spec": spec, "meta": {"location": b3d.Location()}}, spec.thickness_mm
    assert T == pytest.approx(6.1)
    # the catalogue spacer is shorter than the knuckle with its play, so shims on one end are part of the stack; the two screws share the
    # spacer's thread: each reaches in by its length less its washer (and the shims on its side), and their ends must stay apart
    for play in hw["sleeve"]["length_over_knuckle_mm"].values():
        shims = T + play - hw["sleeve"]["length_mm"]
        reach = (hw["screw"]["length_mm"] - hw["washer"]["thickness_mm"], hw["screw"]["length_mm"] - hw["washer"]["thickness_mm"] - shims)
        assert 0.1 <= shims <= 0.5 and sum(reach) < hw["sleeve"]["length_mm"] - 0.2 and min(reach) >= 2.5      # 0.64 d at the least: a short thread
    z = {k: (v.bounding_box().min.Z, v.bounding_box().max.Z) for k, v in clevis_kit.pivot_solids(joint, "T4C").items()}
    assert set(z) == {"sleeve", "washer_head", "washer_nut", "screw_head", "screw_head_far"}
    proud = (-0.5 * T - z["screw_head"][0], z["screw_head_far"][1] - 0.5 * T)
    assert proud == pytest.approx((1.0 + 0.9, 0.15 + 1.0 + 0.9))                                           # washer and head; the far face also the play
    issued = {k: (v.bounding_box().min.Z, v.bounding_box().max.Z) for k, v in clevis_kit.pivot_solids(joint, "S5C").items()}
    assert set(issued) == {"sleeve", "washer_head", "washer_nut", "screw_head", "nut"}
    assert (-0.5 * T - issued["screw_head"][0], issued["nut"][1] - 0.5 * T) == pytest.approx((1.0 + 2.75, 0.15 + 1.0 + 2.7))   # the issued stack, drawn as before
    # the washers are centred by the screws in the spacer's own thread: no sleeve bore to float in. The smallest screw is a bound from memory
    f, f0 = clevis_kit.pivot_float("T4C", hole_diameter_mm=8.2), clevis_kit.pivot_float("S5C", hole_diameter_mm=8.2)
    assert f["washer_offset_from_hole_centre_mm"]["nominal"] == pytest.approx(0.1 + 0.0 + 0.15)
    assert f["washer_offset_from_hole_centre_mm"]["largest"] == pytest.approx(0.1 + 0.5 * (4.0 - 3.838) + 0.5 * (4.3 - 3.838))
    assert f0["rim_margin_in_seat_ring_mm"]["least"] < f["rim_margin_in_seat_ring_mm"]["least"] < f["rim_margin_in_seat_ring_mm"]["nominal"]
    # the contact model gets the same bearing elements (the washers) and a text that describes this stack, not the through screw's
    ret, ret0 = clevis_kit.pivot_retention("T4C"), clevis_kit.pivot_retention("S5C")
    assert {k: v for k, v in ret.items() if k not in ("hardware", "interface")} == {k: v for k, v in ret0.items() if k not in ("hardware", "interface")}
    assert "its own screw" in ret["interface"] and "84 %" not in ret["interface"] and "84 %" in ret0["interface"]
