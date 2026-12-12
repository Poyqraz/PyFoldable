"""The 13-inch (330.2 mm) full-rotor derivative (``reports/prototype_13in_20261118/full_rotor_13in_20261209``): its pivot S3C as one
stack for CAD, bill of materials and clearance, without touching the issued pivots or joint identities. The record's own numbers
need the private blade and are not regenerated here."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
P13 = ROOT / "reports/prototype_13in_20261118"
# the pivot entries as issued before S3C was added (2026-12-09): their content may not change with it
ISSUED_PIVOTS_SHA256 = "5f4a20137107338ffb44029c6fad39d84c88efa2c9068841d0d1b8475546ff2f"


def _issued_pivots_sha256():
    from pyfoldable.prototype import clevis_kit
    issued = {k: clevis_kit.PIVOT_HARDWARE[k] for k in ("S5", "S5C", "H12", "T4C")}
    return hashlib.sha256(json.dumps(issued, sort_keys=True).encode()).hexdigest()


def test_adding_s3c_leaves_the_issued_pivots_and_the_issued_joint_identity_unchanged():
    from pyfoldable.prototype import clevis
    assert _issued_pivots_sha256() == ISSUED_PIVOTS_SHA256
    issued = json.loads((P13 / "CT4_clevis_specimen/predictions.json").read_text(encoding="utf-8"))["joint_sha256"]
    ct4 = clevis.ClevisSpec(**json.loads((P13 / "CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])
    assert clevis.identity(clevis.reference_design(ROOT), ct4) == issued


def test_s3c_is_one_m3_stack_with_an_ultra_low_head_and_a_thin_nut():
    """Sleeve 4.5 x 3.2 as the pin, ISO 7089 M3 washers on both ends, NBK SSH-M3 (head 6.0 x 1.3) on the suction side, ISO 4035 M3 thin
    nut on the pressure side. The washer seat covers the largest washer float with a margin; nothing purchased or measured."""
    b3d = pytest.importorskip("build123d")
    from pyfoldable.prototype import clevis, clevis_kit
    hw = clevis_kit.PIVOT_HARDWARE["S3C"]
    assert (hw["sleeve"]["outer_diameter_mm"], hw["sleeve"]["bore_mm"]) == (4.5, 3.2)
    assert (hw["washer"]["outer_diameter_mm"], hw["washer"]["bore_mm"], hw["washer"]["thickness_mm"]) == (7.0, 3.2, 0.5)
    assert (hw["screw"]["thread"], hw["screw"]["head_diameter_mm"], hw["screw"]["head_height_mm"], hw["screw"]["socket_mm"]) == ("M3", 6.0, 1.3, 1.5)
    assert (hw["nut"]["thread"], hw["nut"]["across_flats_mm"], hw["nut"]["height_mm"]) == ("M3", 5.5, 1.8)
    # sources read on 2026-12-11: the maker's catalogue page (screw), the maker's drawing (sleeve), distributor tables (washer) and the
    # standard's preview (nut); catalogue values, nothing purchased or measured
    assert "NBK catalogue p.590" in hw["screw"]["source"] and "misumi" in hw["screw"]["source"] and hw["sleeve"]["source"].startswith("https://www.lyntron.com/")
    assert "ISO 7089" in hw["washer"]["source"] and "ISO 4035" in hw["nut"]["source"] and "nothing purchased or measured" in hw["status"]
    assert hw["sleeve"]["length_over_knuckle_mm"] == {"nominal": 0.15, "largest": 0.35}
    spec = clevis.ClevisSpec(tongue_mm=1.6, cheek_mm=1.2, pin_diameter_mm=4.5, hole_clearance_mm=0.2)
    joint, T = {"spec": spec, "meta": {"location": b3d.Location()}}, spec.thickness_mm
    assert T == pytest.approx(4.5) and spec.hole_diameter_mm == pytest.approx(4.7)
    z = {k: (v.bounding_box().min.Z, v.bounding_box().max.Z) for k, v in clevis_kit.pivot_solids(joint, "S3C").items()}
    assert set(z) == {"sleeve", "washer_head", "washer_nut", "screw_head", "nut"}
    assert (-0.5 * T - z["screw_head"][0], z["nut"][1] - 0.5 * T) == pytest.approx((0.5 + 1.3, 0.15 + 0.5 + 1.8))
    f = clevis_kit.pivot_float("S3C", hole_diameter_mm=spec.hole_diameter_mm)
    assert f["washer_offset_from_hole_centre_mm"]["nominal"] == pytest.approx(0.1 + 0.1 + 0.1)
    assert f["washer_offset_from_hole_centre_mm"]["largest"] == pytest.approx(0.1 + 0.5 * (3.2 - 2.874) + 0.5 * (3.38 - 2.874))
    # the seat radius is the washer's radius plus the largest float, rounded up: the rim stays on the flat ring with a margin
    assert hw["seat_radius_mm"] == pytest.approx(4.2) and 0.15 <= f["rim_margin_in_seat_ring_mm"]["least"] < f["rim_margin_in_seat_ring_mm"]["nominal"]
    assert f["sleeve_end"]["bearing_width_at_the_worst_point_mm"]["least"] > 0.0
    ret = clevis_kit.pivot_retention("S3C")
    assert ret["head"] == {"diameter_mm": 7.0, "height_mm": 0.5} and (ret["axial_gap_mm"], ret["axial_gap_max_mm"]) == (0.15, 0.35)
