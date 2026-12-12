"""The R13B hub's swept root cavity (``reports/prototype_13in_20261118/r13_closure_20261210/tools/hub2.py``): a section of the
root, swept along the hub axis toward a half's split face, so the root drops straight into the lower half and the upper half
closes straight over it. Checked on a synthetic tilted, cambered section; the hub itself needs the private blade."""
import hashlib
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "reports/prototype_13in_20261118/r13_closure_20261210/tools"


@pytest.fixture()
def hub2(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import hub2
    return hub2


def section(beta_deg, k):
    t = np.linspace(0.0, 2.0 * np.pi, k, endpoint=False)
    x0 = 6.0 * np.cos(t)
    z0 = np.sin(t) + 0.6 * (1.0 - (x0 / 6.0) ** 2)                 # cambered
    b = np.radians(beta_deg)
    return np.column_stack([x0 * np.cos(b) - z0 * np.sin(b) - 3.0, np.full(k, 15.0), x0 * np.sin(b) + z0 * np.cos(b) + 4.0])


def inside(poly, p):
    x, z = poly[:, 0], poly[:, 2]
    c = False
    for i in range(len(x)):
        j = i - 1
        if (z[i] > p[1]) != (z[j] > p[1]) and p[0] < (x[j] - x[i]) * (p[1] - z[i]) / (z[j] - z[i]) + x[i]:
            c = not c
    return c


@pytest.mark.parametrize("sense", [1.0, -1.0])
def test_the_swept_section_holds_the_root_section_and_everything_beyond_it_toward_the_split_face(hub2, sense):
    z_lim = 4.0 + sense * hub2.SHADOW_BEYOND
    ne, ns, nt = hub2.SHADOW_N
    corners = set()
    for beta in (46.0, 40.0):                                     # two sections of a twisting root
        q = section(beta, hub2.SHADOW_DENSE)
        s = hub2.shadow_ring(q, sense, z_lim)
        assert s.shape == (ne + 2 * ns + nt + 2, 3) and np.allclose(s[:, 1], 15.0)
        assert 0.5 * np.sum(s[:, 0] * np.roll(s[:, 2], -1) - np.roll(s[:, 0], -1) * s[:, 2]) > 0       # the loft's ring orientation
        assert s[:, 0].min() == pytest.approx(q[:, 0].min(), abs=1e-9) and s[:, 0].max() == pytest.approx(q[:, 0].max(), abs=1e-9)
        assert s[0, 0] == pytest.approx(q[:, 0].min(), abs=1e-9)                                        # starts at the envelope's first point
        at_lim = np.flatnonzero(np.abs(s[:, 2] - z_lim) < 1e-9)
        corners.add((int(at_lim[0]), int(at_lim[-1])))
        c = q[:, [0, 2]].mean(axis=0)
        assert all(inside(s, c + 0.995 * (p - c)) for p in q[::10, [0, 2]])                             # the section is inside
        top = q[np.argmax(sense * q[:, 2])]
        assert inside(s, (top[0], top[2] + sense * 0.5))                                                # swept toward the split face
        far, low = q[np.argmax(q[:, 0])], q[np.argmin(sense * q[:, 2])]
        assert not inside(s, (far[0] + 0.05, far[2])) and not inside(s, (low[0], low[2] - sense * 0.05))   # nothing beside or behind
    assert len(corners) == 1                                       # corners at the same index in every section: the ruled loft does not twist


def test_a_section_reaching_the_end_of_the_sweep_is_refused(hub2):
    with pytest.raises(hub2.clevis.KernelFailure, match="sweep's end"):
        hub2.shadow_ring(section(46.0, 960), 1.0, 4.0 + 4.0)


def test_the_clamp_hardware_stays_inside_the_rim_and_a_larger_bolt_circle_is_refused(hub2, monkeypatch):
    m = hub2.rim_margins()
    assert m["counterbore_to_rim_mm"] == pytest.approx(0.8) and m["trap_corner_to_rim_mm"] == pytest.approx(1.0668, abs=1e-3)
    assert m["washer_inside_counterbore_on_radius_mm"] == pytest.approx(0.2) and m["nut_inside_trap_on_each_flat_mm"] == pytest.approx(0.1)
    monkeypatch.setattr(hub2, "CIRCLE", 30.0)                       # the audit's defect: washer and counterbore beyond the rim
    with pytest.raises(SystemExit, match="rim"):
        hub2.rim_margins()
    monkeypatch.setattr(hub2, "CIRCLE", 27.0)
    monkeypatch.setitem(hub2.HW, "trap_across_flats_mm", float("nan"))      # a NaN margin fails too, whatever its place in min()
    with pytest.raises(SystemExit, match="rim"):
        hub2.rim_margins()


def _probed(wall, hole=0.8):
    tables = {"vertical_grid": "smallest_cover_by_feature", "radial_grid": "smallest_rim_wall_by_feature", "normal_rays": "smallest_by_feature"}
    half = {fam: {t: {"rim beside the airfoil cut (lower)": {"mm": 0.004}, "clamp hardware": {"mm": wall}}} for fam, t in tables.items()}
    return {"probes": {"gobek_alt": half, "gobek_ust": half}, "hole_lines_rim_wall_mm": {"gobek_ust counterbore": [0.8, hole, 0.8, 0.8]}}


@pytest.mark.parametrize("wall, hole, passes", [(0.8, 0.8, True), (0.3, 0.8, False), (float("nan"), 0.8, False), (0.8, float("nan"), False)])
def test_a_load_bearing_wall_below_the_rule_stops_the_record_but_the_rim_feather_edge_does_not(hub2, wall, hole, passes):
    if passes:
        assert hub2.gate_sections(_probed(wall, hole))["checked"] is True
    else:
        with pytest.raises(SystemExit, match="below"):
            hub2.gate_sections(_probed(wall, hole))


def test_the_first_contact_search_finds_a_dip_between_samples_and_certifies_a_clear_sweep(hub2):
    found = hub2.first_contact(lambda t: max(0.0, 0.3 * (4.935 - t)), 10.0, 0.5, 20.0)
    assert found["deg"] == pytest.approx(4.935, abs=5e-3)
    rate = 9.0                                                      # mm per radian (synthetic): how fast a rigid turn closes the gap
    dip = lambda t: max(0.0, rate * abs(np.radians(t - 3.27)) - 5e-4)      # noqa: E731  as steep as that turn allows
    assert dip(3.0) > 1e-3 and dip(3.5) > 1e-3                      # both neighbouring samples are clear
    assert hub2.first_contact(dip, 10.0, 0.5, rate)["deg"] == pytest.approx(3.27, abs=0.01)
    two = lambda t: min(dip(t + 0.15), dip(t - 0.11))               # noqa: E731  two dips in one interval: 3.12 and 3.38 deg
    assert two(3.0) > 1e-3 and two(3.5) > 1e-3
    assert hub2.first_contact(two, 10.0, 0.5, rate)["deg"] == pytest.approx(3.12, abs=0.01)      # the first, not the second
    clear = hub2.first_contact(lambda t: 0.5 + 0.01 * t, 10.0, 0.5, rate)
    assert clear["deg"] is None and clear["no_contact_between_samples"] is True


def test_every_probed_minimum_is_published_as_a_band(hub2):
    assert [hub2._wall_band(v) for v in (0.004, 0.554, 1.541, 2.597, 3.94)] == ["below 0.45", "0.45 to 1", "1 to 2", "2 to 3", "3 or more"]
    probes = {h: {"vertical_grid": {"smallest_cover_by_feature": {"airfoil/spar cut (lower)": {"mm": 1.733}, "shank bore (lower)": {"mm": 3.0}}}}
              for h in ("gobek_alt", "gobek_ust")}
    assert hub2._mins(probes, "vertical_grid", "smallest_cover_by_feature") == {"airfoil/spar cut (lower)": "1 to 2", "shank bore (lower)": "3 or more"}


def test_bolt_pair_angle_runs_wrap_at_180(hub2):
    assert hub2._ranges([0.0, 1.0, 2.0, 60.0, 178.0, 179.0]) == [[-2.0, 2.0], [60.0, 60.0]]


def test_the_bolt_stack_keeps_the_head_below_the_face_the_tip_inside_and_the_whole_nut_engaged(hub2):
    bs = hub2.bolt_stack()
    st = bs["rows"][bs["length_mm"]]
    assert bs["length_mm"] == 10 and st["counterbore_depth_mm"] == pytest.approx(3.8) and st["trap_depth_mm"] == pytest.approx(4.4)
    assert min(st["head_below_upper_face_mm"]) >= 0.0 and min(st["tip_below_lower_face_mm"]) >= 0.0 and min(st["tip_beyond_nut_mm"]) > 0.0
    assert bs["rows"][12]["feasible"] is False and hub2.gap_window() == pytest.approx({"min": 0.5, "nominal": 0.8, "max": 1.1})


def test_the_pivot_hardware_force_adds_to_the_cheeks_pin_force_term_and_not_to_the_tongue_or_the_couple(hub2):
    """The joint's hand rows (``clevis.strength``) carry the outer blade's force P on the pin and its couple C. The pivot hardware
    is clamped on the sleeve and bears on the two cheek holes through it, so its own centrifugal force F (m r w^2 at its centre
    of mass) adds to the cheeks' P terms only, not to the couple term and not to the tongue; the cheek nearer the hardware's
    centre of mass (e along the pin from the knuckle's mid-plane) takes F (1/2 + |e| / arm), arm between the cheek mid-planes.
    Synthetic sizes, masses and radii."""
    w = 6000.0 * np.pi / 30.0
    dp, tc, tt, g, P, pair = 4.0, 1.0, 1.5, 0.25, 100.0, 4.0
    arm = tt + 2.0 * g + tc

    def row(key, stress):
        return {"key": key, "stress_mpa": stress, "allowable_mpa": 40.0, "utilisation_with_safety_factor": 2.0 * stress / 40.0}
    alt = {"spec": {"pin_diameter_mm": dp, "cheek_mm": tc, "tongue_mm": tt, "axial_gap_mm": g}, "safety_factor": 2.0,
           "loads": {"6000 rpm, exploratory": {"rpm": 6000.0, "pin_force_inplane_n": P, "hand_rows": [
               row("bearing_cheeks", P / (2.0 * dp * tc) + pair / (dp * tc)), row("net_cheeks", 5.0), row("cheek_root", 10.0),
               row("bearing_tongue", 15.0)]}}}
    L = {"masses_g": {"pivot_steel": 2.0}, "cg_mm": {"pivot_steel": [30.0, 40.0, 1.0]}, "pivot_axial_cg_mm": -0.6}  # 2 g at 50 mm
    r = hub2.joint_rows_with_pivot(alt, L)["6000"]
    f, share = 2e-3 * 0.05 * w * w, 0.5 + 0.6 / arm
    k = 1.0 + 2.0 * share * f / P                                    # the more loaded cheek's force over its half of P
    assert r["hardware_force_n"] == pytest.approx(f) and r["share_of_the_nearer_cheek"] == pytest.approx(share)
    assert r["bearing_cheeks"] == pytest.approx(2.0 * (P / (2.0 * dp * tc) + share * f / (dp * tc) + pair / (dp * tc)) / 40.0)
    assert r["bearing_cheeks"] < 2.0 * (P / (2.0 * dp * tc) + pair / (dp * tc)) * k / 40.0              # the couple is not scaled
    assert r["net_cheeks"] == pytest.approx(2.0 * 5.0 * k / 40.0) and r["cheek_root_upper_bound"] == pytest.approx(2.0 * 10.0 * k / 40.0)
    assert r["bearing_tongue"] == pytest.approx(2.0 * 15.0 / 40.0)                                    # the tongue does not carry it


def test_the_run_record_names_what_a_change_of_the_pivot_replaced_and_keeps_it_on_later_runs(hub2, tmp_path):
    """``_run_record``: the code and both blade STEPs by sha256; ``replaces`` is set by the run that changes the pivot's geometry
    (a record without a run is the envelopes' era), kept with its source by later runs, and empty after a fresh build."""
    inner, outer = tmp_path / "inner.step", tmp_path / "outer.step"
    inner.write_bytes(b"inner")
    outer.write_bytes(b"outer")
    L = {"pivot_geometry": "real parts (synthetic)"}
    first = hub2._run_record("test", inner, outer, L, {"mass": {"pivot_steel_per_blade_g": 1.6, "rotor_g": 47.9}})
    assert first["replaces"] == {"pivot_steel_per_blade_g": 1.6, "rotor_g": 47.9}
    assert set(first["code_sha256_by_file"]) == {"hub2.py", "clevis_kit.py", "mass.py"}
    assert first["inputs_sha256"] == {"inner_step": hashlib.sha256(b"inner").hexdigest(), "outer_step": hashlib.sha256(b"outer").hexdigest()}
    later = hub2._run_record("test", inner, outer, L, {"mass": {"pivot_steel_per_blade_g": 1.5, "rotor_g": 47.6},
                                                       "loads_run": {**first, "replaces_source": "a backup"}})
    assert later["replaces"] == first["replaces"] and later["replaces_source"] == "a backup"
    assert hub2._run_record("test", inner, outer, L, None)["replaces"] is None
