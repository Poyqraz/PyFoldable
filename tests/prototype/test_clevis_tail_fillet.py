"""The radius where the stop tail leaves the tongue's tab: geometry, identity, and what it adds to the solid."""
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


def test_the_fillet_circle_touches_the_flank_and_the_tab_circle():
    R, rho = 16.0, 2.0                           # any tab radius: the relations below hold for every one (a candidate's own is private)
    for flank, side in ((248.0, -1), (292.0, 1)):
        f = clevis.tail_root_fillet(R, flank, side, rho)
        c, e = f["centre"], f["flank_dir"]
        assert np.linalg.norm(c) == pytest.approx(R + rho)                              # tangent to the tab circle from outside
        assert abs(c[0] * e[1] - c[1] * e[0]) == pytest.approx(rho)                     # at its radius from the flank line
        assert np.linalg.norm(f["on_tab"]) == pytest.approx(R) and np.linalg.norm(f["on_tab"] - c) == pytest.approx(rho)
        assert np.linalg.norm(f["on_flank"] - c) == pytest.approx(rho) and f["on_flank"] @ e == pytest.approx(np.linalg.norm(f["on_flank"]))
        # on the side away from the tail, whose axis is at 270 degrees
        assert side * (math.degrees(math.atan2(c[1], c[0])) % 360.0 - flank) > 0


def test_a_zero_fillet_is_not_part_of_the_identity_and_a_radius_is(spec):
    d = clevis.reference_design(ROOT)
    issued = clevis.identity(d, spec)
    assert issued.startswith("3294b58688e6")                                            # the issued CT4 joint, unchanged by the new field
    assert clevis.identity(d, replace(spec, tail_root_fillet_mm=0.0)) == issued
    assert clevis.identity(d, replace(spec, tail_root_fillet_mm=2.0)) != issued
    assert any("tail_root_fillet_mm" in e for e in clevis.validate(d, replace(spec, tail_root_fillet_mm=0.5 * spec.tab_radius_mm)))
    assert any("tail_root_fillet_mm" in e for e in clevis.validate(d, replace(spec, tail_root_fillet_mm=-1.0)))


def test_the_fillet_adds_two_small_corner_fills_to_the_tongue_and_nothing_to_the_clevis(spec):
    pytest.importorskip("build123d")
    d, rho = clevis.reference_design(ROOT), 2.0
    sharp = clevis.build(d, spec, stub_mm=clevis.SPECIMEN_STUB_MM)
    rounded = clevis.build(d, replace(spec, name="CT4-rf2", tail_root_fillet_mm=rho), stub_mm=clevis.SPECIMEN_STUB_MM)
    added = clevis.volume(rounded["outer"]) - clevis.volume(sharp["outer"])
    # per corner: the triangle pin - flank tangent point - fillet centre, less the fillet's sector and the tab's sector
    R, t = spec.tab_radius_mm, math.sqrt((spec.tab_radius_mm + rho) ** 2 - rho ** 2)
    fill = 0.5 * t * rho - 0.5 * rho ** 2 * math.atan2(t, rho) - 0.5 * R ** 2 * math.atan2(rho, t)
    assert added == pytest.approx(2 * fill * spec.tongue_mm, rel=0.03)                  # 3.2 mm³ on the CT4 tongue
    assert clevis.volume(rounded["inner"]) == pytest.approx(clevis.volume(sharp["inner"]), abs=1e-3)
    assert rounded["meta"]["tail_root_fillet_mm"] == rho and sharp["meta"]["tail_root_fillet_mm"] == 0.0
