"""'Prototip' page: explicit build, stale results and downloads, fail-closed errors, exploration, real CAD smoke."""
import io
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pyfoldable.application import prototype_ui
from pyfoldable.prototype import explore, export, loads, mass, strength
from pyfoldable.prototype.mass import MassProps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_research_release_ui import ANALYSIS, app, go  # noqa: E402

PAGE = "Prototip"
ROOT = Path(__file__).resolve().parents[2]
META = {"stop_x_mm": (-14.0, -6.1), "stop_z_mm": (-1.4, 2.6), "nose_z_mm": (-1.4, 5.0),
        # fully fused stop blocks (what cad.build measures on an ideal joint)
        "stop_root": {"nose": {"area_mm2": 31.6, "centroid_mm": [-10.0, 101.0, 5.0], "extent_mm": [7.9, 4.0, 0.0],
                               "box_mm": [-14.0, -6.1, 99.0, 103.0, -1.4, 5.0]},
                      "pad": {"area_mm2": 31.6, "centroid_mm": [-6.1, 97.0, 0.6], "extent_mm": [0.0, 4.0, 4.0],
                              "box_mm": [-14.0, -6.1, 95.0, 99.0, -1.4, 2.6]}}}
TETRA = (np.array([[0.0, 99.0, 0.0], [10.0, 99.0, 0.0], [0.0, 120.0, 0.0], [0.0, 99.0, 5.0]]),
         np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]))


def text(at):
    return " ".join(x.value for kind in ("caption", "markdown", "info", "warning", "error") for x in getattr(at, kind))


def specs(at):
    return [json.loads(c.proto.spec) for c in at.get("plotly_chart")]


def _arr(x):
    """A plotly JSON array: a list or a base64 typed array ({dtype, bdata})."""
    import base64
    if isinstance(x, dict):
        return np.frombuffer(base64.b64decode(x["bdata"]), dtype=x["dtype"])
    return np.asarray(x, dtype=float)


def downloads(at):
    """Result downloads (the measurement kits and record templates are always offered when a package exists)."""
    return [b for b in at.get("download_button")
            if b.key not in ("proto_fit_template", "proto_fit_kit_zip", "proto_kitgen_zip", "proto_pp_zip", "proto_cl_zip",
                             "proto_pp_template", "proto_cl_template",
                             "proto_rp_json", "proto_rp_3mf_0", "proto_rp_3mf_1")]     # stored records of the real-profile study


def _sweep():
    th = [-float(a) for a in range(2, 181)]
    gap = [2.0 + a / 40 for a in th]
    return {"angles_deg": th, "gap_mm": gap, "gap_play_mm": [g - 0.8 for g in gap],
            "nose_gap_mm": [float("inf") if -a < 10 else 3.0 + a / 30 for a in th],
            "where": [(-2.6, 74.9, 24.3)] * len(th),
            "min_gap_mm": -1.75, "min_gap_angle_deg": -150.0, "min_gap_play_mm": -2.55, "min_gap_play_angle_deg": -150.0,
            "required_travel_deg": 150.0, "body_clear_to_deg": 59.0, "folded_stop_deg": 91.0, "clear_travel_deg": 59.0,
            "full_travel_clear": False, "body_clear": False, "full_travel_clear_with_play": False,
            "required_offset_mm": 7.75, "required_offset_with_play_mm": 8.55, "joint_running_gap_mm": 0.3,
            "play": {"radial_play_mm": 0.2, "axial_play_mm": 0.3, "tilt_rad": 0.0545, "tilt_deg": 3.13,
                     "tilt_limited_by": "lug yüz aralığı", "tip_droop_mm": 3.9},
            "body_clearance_mm": 0.5, "method": "sahte tarama"}


def _result(d):
    """A complete evaluate() result without the CAD kernel (loads and strength are the real functions)."""
    mp = MassProps(4.0, (3.9, 120.0, 5.5), ((300.0, 0.0, 0.0), (0.0, 50.0, 0.0), (0.0, 0.0, 330.0)), 3200.0, "sahte")
    parts = SimpleNamespace(design=d, proximal="P", distal="D", hardware={"pin": "H"}, pin_axis=(0.0, 99.0), meta=META)
    load = loads.deployed(mp, d, META, 6000.0)
    rows = strength.checks(load, d, META)
    gov = strength.governing(rows)
    return {"design": d, "parts": parts, "sweep": _sweep(), "reasons": ["Gövdeler 59°'de çakışıyor (sahte)"],
            "eligible": False, "alignment": {"step_mm": d.connection.axial_offset_mm, "face_gap_mm": 0.3,
                                             "nose_ahead_of_le_mm": 2.0, "proximal_boss_below_surface_mm": 0.07,
                                             "distal_boss_above_surface_mm": 0.0, "head_below_proximal_surface_mm": 1.57,
                                             "clip_above_distal_surface_mm": 0.93, "lug_midplane_offset_mm": 4.3,
                                             "stack_thickness_mm": 8.3, "relief_radius_mm": 6.1, "hardware_inside_relief": True},
            "mass": {"proximal": mp, "distal": mp, "pin_set": mp, "blade": mp, "hardware": {},
                     "fold": mass.fold_mechanism_equivalent(mp, d)},
            "loads": load, "strength": rows, "governing": {"key": gov["key"], "label": gov["label"], "rpm_limit": gov["rpm_limit"]}}


@pytest.fixture()
def fake(monkeypatch):
    calls = []
    monkeypatch.setattr(explore, "evaluate", lambda d, rpm=None: calls.append(d.identity) or _result(d))
    monkeypatch.setattr(prototype_ui, "_mesh", lambda shape: TETRA)
    monkeypatch.setattr(prototype_ui, "_printability", lambda parts: [
        {"check": "Delik çevresi et kalınlığı", "value": "3.90 mm", "ok": True, "note": "≥ 2 çevre duvarı"},
        {"check": "Tabla sığması: rotor_hub_proximal", "value": "340×40×20 mm", "ok": False, "note": "tabla 256×256×256"}])
    return calls


def _fake_export(parts, folder, evaluation=None):
    folder.mkdir(parents=True)
    (folder / "summary.md").write_text("# Hesap özeti (sahte)\n", encoding="utf-8")
    return {"report": {}, "files": [("ab" * 32, "summary.md")]}


def test_page_renders_without_cad_and_builds_only_on_the_button(fake):
    at = go(app(), PAGE)
    assert not fake and not specs(at) and not downloads(at)
    t = text(at)
    assert "Fiziksel yeterlilik: yok" in t and "azami devir" in t and "motor bağlantısı" in t
    assert "Düzlem A: z = 0" in t and "pim boyu" in t
    at.number_input(key="proto_operating.max_rpm").set_value(5200.0).run()
    assert not fake and "azami devir" not in at.warning[0].value      # the owner input leaves the missing list
    at.button(key="proto_build").click().run()
    assert not at.exception and len(fake) == 1
    assembly, clearance, side, plan, need = specs(at)
    assert len(assembly["frames"]) == 15                                  # 0, −10 … −140 (the default stowed angle)
    assert [s["label"] for s in assembly["layout"]["sliders"][0]["steps"]][-2:] == ["-130", "-140"]
    scene = assembly["layout"]["scene"]                     # fixed ranges over every pose: the playback does not rescale
    assert scene["aspectmode"] == "manual"
    for axis in "xyz":
        lo, hi = scene[f"{axis}axis"]["range"]
        pts = np.concatenate([_arr(fr["data"][0][axis]) for fr in assembly["frames"]] + [_arr(assembly["data"][0][axis])])
        assert lo <= pts.min() and pts.max() <= hi
    names = [tr.get("name") for tr in clearance["data"]]
    assert names == ["Nominal boşluk", "En kötü oynama ile", "Stop burnu boşluğu"]
    labels = [a["text"] for a in clearance["layout"]["annotations"]]
    assert "katlanmış stop (burun teması)" in labels and "açık katlanma" in labels
    t = text(at)
    assert "Belirleyici kontrol" in t and "Parça niteliklendirmesi değildir" in t and "FoldMechanism" in t
    assert "Gövdeler 59°'de çakışıyor" in t and "Basılabilirlik kontrolü geçmedi: Tabla sığması" in t
    assert any("5200 RPM (sahibin azami devri)" in list(df.value.get("Durum", [])) for df in at.dataframe)
    assert any("UYGUN DEĞİL" in list(df.value.get("Sonuç", [])) for df in at.dataframe)
    go(at, ANALYSIS)
    go(at, PAGE)                                    # navigation keeps inputs and the result; nothing reruns
    assert at.number_input(key="proto_operating.max_rpm").value == 5200.0
    assert at.number_input(key="proto_connection.lug_interface_z_mm").value is None
    assert len(fake) == 1 and len(specs(at)) == 5


def test_changed_input_marks_the_result_stale_and_removes_the_download(fake, monkeypatch):
    monkeypatch.setattr(export, "export_candidate", _fake_export)
    at = go(app(), PAGE)
    at.button(key="proto_build").click().run()
    assert "Sahibin azami devri verilmedi" in text(at)
    at.button(key="proto_export").click().run()
    assert not at.exception and len(downloads(at)) == 1
    assert any("SHA-256" in df.value.columns for df in at.dataframe)
    ex = at.session_state["_proto_export"]
    identity = at.session_state["_proto_build"]["identity"]
    assert ex["name"] == f"13in-v1_{identity[:8]}.zip"
    assert zipfile.ZipFile(io.BytesIO(ex["zip"])).namelist() == [f"13in-v1_{identity[:8]}/summary.md"]
    at.number_input(key="proto_connection.axial_offset_mm").set_value(6.0).run()
    assert not at.exception and not downloads(at) and not specs(at)
    assert "güncel değil" in text(at) and len(fake) == 1
    at.number_input(key="proto_connection.axial_offset_mm").set_value(5.5).run()    # back to the built design
    assert len(specs(at)) == 5 and len(downloads(at)) == 1


def test_evaluate_failure_is_an_error_and_replaces_an_earlier_success(fake, monkeypatch):
    at = go(app(), PAGE)
    at.button(key="proto_build").click().run()
    assert len(specs(at)) == 5

    def boom(d, rpm=None):
        raise RuntimeError("çekirdek hatası")
    monkeypatch.setattr(explore, "evaluate", boom)
    at.button(key="proto_build").click().run()
    assert not at.exception
    assert any("çekirdek hatası" in e.value for e in at.error)
    assert not specs(at) and not any(b.key == "proto_export" for b in at.button)


def test_unbuildable_geometry_and_a_failed_export_offer_no_result_or_download(fake, monkeypatch):
    at = go(app(), PAGE)
    at.button(key="proto_build").click().run()

    def broken(parts, folder, evaluation=None):
        raise OSError("disk dolu")
    monkeypatch.setattr(export, "export_candidate", broken)
    at.button(key="proto_export").click().run()
    assert not at.exception and not downloads(at) and any("disk dolu" in e.value for e in at.error)
    monkeypatch.setattr(explore, "evaluate", lambda d, rpm=None: {"design": d, "reasons": ["Geometri kurulamadı: stop yok"],
                                                                  "eligible": False})
    at.button(key="proto_build").click().run()
    assert not at.exception and any("stop yok" in e.value for e in at.error)
    assert not specs(at) and not downloads(at) and not any(b.key == "proto_export" for b in at.button)


def test_exploration_keeps_rejected_candidates_with_reasons_and_loads_one_into_the_editor(monkeypatch):
    seen = {}
    grid = [{"connection.axial_offset_mm": 5.0, "planform.twist_scale": 1.0},
            {"connection.axial_offset_mm": 6.0, "planform.twist_scale": 0.35}]

    def run(base, root, axes, rpm=None, progress=None):
        seen["axes"] = axes
        for i, p in enumerate(grid):
            progress(i, len(grid), p)
        rows = [{"axial_offset_mm": 5.0, "twist_scale": 1.0, "uygun": False, "gerekçe": "Gövdeler 53°'de çakışıyor"},
                {"axial_offset_mm": 6.0, "twist_scale": 0.35, "uygun": True, "gerekçe": "—", "açık katlanma [°]": 150}]
        return {"axes": axes, "rows": rows, "results": [(p, {}) for p in grid], "reference_rpm": 6000.0,
                "alternatives": [{"label": "En hafif kanat", "params": grid[1], "identity": "abc", "duplicate": False}]}
    monkeypatch.setattr(explore, "run", run)
    at = go(app(), PAGE)
    assert "9 aday · üst sınır 24" in text(at)
    at.button(key="proto_explore").click().run()
    assert not at.exception
    assert seen["axes"] == {"connection.axial_offset_mm": [5.0, 5.5, 6.0], "planform.twist_scale": [1.0, 0.6, 0.35]}
    table = next(df.value for df in at.dataframe if "gerekçe" in df.value.columns)
    assert list(table["uygun"]) == [False, True] and "çakışıyor" in table["gerekçe"][0]
    assert any("En hafif kanat" in list(df.value.get("Seçenek", [])) for df in at.dataframe)
    at.selectbox(key="proto_candidate").select_index(1).run()
    at.button(key="proto_load").click().run()
    assert not at.exception and not any("Session State" in w.value for w in at.warning)
    assert at.number_input(key="proto_connection.axial_offset_mm").value == 6.0
    assert at.number_input(key="proto_planform.twist_scale").value == 0.35
    assert any("gerekçe" in df.value.columns for df in at.dataframe)     # a loaded candidate keeps the table current
    at.number_input(key="proto_connection.pin_x_mm").set_value(1.0).run()
    assert not any("gerekçe" in df.value.columns for df in at.dataframe) and "aday tablosu" in text(at)
    at.number_input(key="proto_operating.distal_thrust_n").set_value(2.0).run()   # no radius: an input error
    assert at.button(key="proto_build").disabled and at.button(key="proto_explore").disabled


def test_real_cad_build_shows_the_clearance_chart_and_exports_a_zip():
    pytest.importorskip("build123d")
    from pyfoldable.prototype import cad
    at = go(app(), PAGE)
    at.button(key="proto_build").click().run(timeout=240)
    assert not at.exception and "Geometri oluşturulamadı" not in text(at)
    assembly, clearance, side, plan, need = specs(at)
    assert clearance["data"][0]["name"] == "Nominal boşluk"
    assert sum(len(tr["i"]) for tr in assembly["data"]) < 10000           # a coarse preview mesh, not the sweep mesh
    parts = at.session_state["_proto_build"]["result"]["parts"]    # the playback poses the distal like distal_at
    v, _ = cad.tessellate(parts.distal, 0.3)
    w, _ = cad.tessellate(parts.distal_at(-90.0), 0.3)
    r = prototype_ui._rotate(v, parts.pin_axis, -90.0)
    assert np.allclose(r.min(0), w.min(0), atol=0.3) and np.allclose(r.max(0), w.max(0), atol=0.3)
    at.button(key="proto_export").click().run(timeout=300)
    assert not at.exception and len(downloads(at)) == 1
    names = zipfile.ZipFile(io.BytesIO(at.session_state["_proto_export"]["zip"])).namelist()
    assert any(n.endswith("/summary.md") for n in names) and any(n.endswith(".step") for n in names)
    assert any(n.endswith("/SHA256SUMS") for n in names)


def test_alignment_tab_shows_the_deployed_step_the_folded_envelope_and_the_offset_budget(fake):
    at = go(app(), PAGE)
    at.button(key="proto_build").click().run()
    assert not at.exception
    assembly, _, side, plan, need = specs(at)
    assert [tr["name"] for tr in side["data"]][:2] == ["Proksimal uç kesiti (z = 0)", "Distal kök kesiti (z = δ)"]
    for fig in (side, plan):                                  # equal aspect without collapsing in a wide column
        assert fig["layout"]["xaxis"]["constrain"] == "domain" and fig["layout"]["xaxis"]["range"]
    assert assembly["layout"]["scene"]["camera"]["eye"]["z"] < 1.0                 # close enough to read the joint
    assert any(str(tr.get("name", "")).startswith("Katlı zarf R") for tr in plan["data"])
    assert [tr["name"] for tr in need["data"]] == ["Nominal", "Boşlukla"]
    t = text(at)
    assert "Gereken ofset bütçesi" in t and "mekanizma tabanı" in t and "kanat payı" in t
    assert "Belirleyici nokta" in t and "None" not in " ".join(str(v) for df in at.dataframe for v in df.value.to_numpy().ravel())


def test_hinge_zone_inputs_follow_the_joint_and_reach_the_built_design(fake):
    at = go(app(), PAGE)
    at.number_input(key="proto_planform.hinge_zone_mm").set_value(45.0).run()
    at.number_input(key="proto_planform.hinge_twist_factor").set_value(0.5).run()
    assert not at.exception and not at.error
    at.button(key="proto_build").click().run()
    d = at.session_state["_proto_build"]["result"]["design"]
    assert d.planform.hinge_zone_mm == 45.0 and d.planform.hinge_zone_center_mm == d.connection.hinge_radius_mm
    assert d.section(99.0)[1] == pytest.approx(0.5 * prototype_ui.design.default_design(ROOT).section(99.0)[1])


def _kit(tmp_path):
    from pyfoldable.prototype import fit
    from pyfoldable.prototype import design as pd
    d = pd.with_changes(pd.default_design(ROOT, twist_scale=0.6), **{"connection.axial_offset_mm": 9.5})
    pred = fit.predictions(d, 30.0, (9.0, 6.0), 144.0)
    (tmp_path / "predictions.json").write_text(json.dumps(pred), encoding="utf-8")
    (tmp_path / "fit_record_template.json").write_text(fit.template(pred), encoding="utf-8")
    (tmp_path / "SHA256SUMS").write_text("", encoding="utf-8")
    (tmp_path / "3mf").mkdir()
    (tmp_path / "3mf" / "hole_coupon.3mf").write_bytes(b"3mf")
    rec = json.loads(fit.template(pred))
    rec.update(print_printer="P1S", print_material_family="PLA", print_filament_product="PLA", print_slicer="BS",
               pin_grip_length_mm=12.0, washer_stack_mm=1.0, print_nozzle_mm=0.4, print_layer_mm=0.2, print_walls=3,
               print_infill_fraction=1.0, pin_measured_diameter_mm=2.99, coupon_fit=["sıkı", "sıkı", "akıcı", "akıcı", "boşluklu"],
               fit_pair_clearance_mm=0.2, lug_thickness_proximal_mm=6.8, lug_thickness_distal_mm=7.2, axial_float_mm=0.1,
               tilt_load_n=2.0, tilt_range_at_tab_mm=0.4, friction_breakaway_n=0.3, stop_gap_mm=0.0, stop_seats=True,
               measurement_resolution_mm=0.01, repeat_count=3, axial_float_spread_mm=0.02, tilt_range_spread_mm=0.05)
    return json.dumps(rec, ensure_ascii=False)


def test_a_fit_record_is_validated_applied_to_the_design_and_removable(fake, monkeypatch, tmp_path):
    monkeypatch.setattr(prototype_ui, "KITS", {"E": ("E (test kiti)", tmp_path)})
    good = _kit(tmp_path)
    at = go(app(), PAGE)
    assert any(b.key == "proto_fit_template" for b in at.get("download_button"))
    names = zipfile.ZipFile(io.BytesIO(prototype_ui._kit_zip(str(tmp_path), ""))).namelist()
    assert f"{tmp_path.name}/predictions.json" in names and f"{tmp_path.name}/3mf/hole_coupon.3mf" in names
    before = at.session_state["_proto_fit_record"] if "_proto_fit_record" in at.session_state else None
    assert before is None
    at.text_area(key="proto_fit_text").set_value(good.replace('"P1S"', "null")).run()
    at.button(key="proto_fit_apply").click().run()
    assert "Ölçüm kaydı kullanılamadı" in text(at) and "print_printer" in text(at)
    assert "Ölçüm kaydı uygulanıyor" not in text(at)
    at.text_area(key="proto_fit_text").set_value(good).run()
    at.button(key="proto_fit_apply").click().run()
    assert not at.exception and "Ölçüm kaydı uygulanıyor" in text(at)          # in the same run, no lag
    assert "aktarılmış" in text(at) and "en kötü durum modelinde" in text(at)      # B-like kit on the default design
    assert any("Eksenel boşluk" in list(df.value.get("Büyüklük", [])) for df in at.dataframe)
    at.button(key="proto_build").click().run()
    d = at.session_state["_proto_build"]["result"]["design"]
    assert d.connection.measured_axial_play_mm == pytest.approx(0.1) and d.connection.play_record_sha256
    at.button(key="proto_fit_clear").click().run()
    assert "Ölçüm kaydı uygulanıyor" not in text(at) and "güncel değil" in text(at)    # the measured build is now stale
    at.text_area(key="proto_fit_text").set_value(good).run()
    at.button(key="proto_fit_apply").click().run()
    assert "Ölçüm kaydı uygulanıyor" in text(at)
    at.text_area(key="proto_fit_text").set_value("[" * 5000).run()
    at.button(key="proto_fit_apply").click().run()                         # a failed paste drops the older record
    assert not at.exception and "Ölçüm kaydı kullanılamadı" in text(at) and "Ölçüm kaydı uygulanıyor" not in text(at)


def test_kit_generator_writes_the_editor_design_kit_and_goes_stale_on_change(fake, monkeypatch, tmp_path):
    from pyfoldable.prototype import fit
    monkeypatch.setattr(prototype_ui, "KITS", {"E": ("E (test kiti)", tmp_path)})
    _kit(tmp_path)
    made = []

    def fake_kit(d, folder, clearances=fit.FIT_PAIR_CLEARANCES_MM):
        made.append(d.identity)
        (folder / "3mf").mkdir(parents=True)
        (folder / "3mf" / "fit_proximal_c0p20.3mf").write_bytes(b"3mf")
        (folder / "README.md").write_text("# kit", encoding="utf-8")
        return {"predictions": fit.predictions(d, 30.0, (8.0, 2.5), 144.0), "files": []}
    monkeypatch.setattr(fit, "export_kit", fake_kit)
    at = go(app(), PAGE)
    at.number_input(key="proto_connection.axial_offset_mm").set_value(6.5).run()
    at.button(key="proto_kitgen").click().run()
    assert not at.exception and len(made) == 1
    gen = at.session_state["_proto_kitgen"]
    names = zipfile.ZipFile(io.BytesIO(gen["zip"])).namelist()
    assert any(n.endswith("3mf/fit_proximal_c0p20.3mf") for n in names) and gen["name"].startswith("fit_kit_13in-v1_")
    assert any(b.key == "proto_kitgen_zip" for b in at.get("download_button"))
    at.radio(key="proto_fit_kit").set_value("G").run()                 # the generated kit is a record source
    pred = at.session_state["_proto_kitgen"]["pred"]
    rec = json.loads(fit.template(pred))
    rec.update(print_printer="P1S", print_material_family="PLA", print_filament_product="PLA", print_slicer="BS",
               pin_grip_length_mm=12.0, washer_stack_mm=1.0, print_nozzle_mm=0.4, print_layer_mm=0.2, print_walls=3,
               print_infill_fraction=1.0, pin_measured_diameter_mm=3.0, coupon_fit=["sıkı", "akıcı", "akıcı", "akıcı", "boşluklu"],
               fit_pair_clearance_mm=0.2, lug_thickness_proximal_mm=pred["lug_thicknesses_mm"][0],
               lug_thickness_distal_mm=pred["lug_thicknesses_mm"][1], axial_float_mm=0.1, tilt_load_n=2.0,
               tilt_range_at_tab_mm=0.5, friction_breakaway_n=0.3, stop_gap_mm=0.0, stop_seats=True,
               measurement_resolution_mm=0.01, repeat_count=3, axial_float_spread_mm=0.02, tilt_range_spread_mm=0.05)
    at.text_area(key="proto_fit_text").set_value(json.dumps(rec, ensure_ascii=False)).run()
    at.button(key="proto_fit_apply").click().run()
    assert not at.exception and "doğrudan" in text(at) and "13in-v1" in text(at)
    at.button(key="proto_fit_clear").click().run()
    at.number_input(key="proto_connection.axial_offset_mm").set_value(7.0).run()
    assert not any(b.key == "proto_kitgen_zip" for b in at.get("download_button"))
    assert "oluşturulan ölçüm kiti bu tasarıma ait değil" in text(at)


def test_pin_diameter_input_switches_to_the_matched_pin_set(fake):
    at = go(app(), PAGE)
    at.number_input(key="proto_connection.pin_diameter_mm").set_value(4.0).run()
    assert not at.exception and not at.error
    at.button(key="proto_build").click().run()
    d = at.session_state["_proto_build"]["result"]["design"]
    assert d.hardware.pin_nominal_mm == 4.0 and d.hardware.clip_od_mm == pytest.approx(7.3)
    at.number_input(key="proto_connection.pin_diameter_mm").set_value(3.5).run()
    assert any("katalog pim seti yok" in e.value for e in at.error)


def _pp_record(**over):
    from pyfoldable.prototype import fit
    base = ROOT / prototype_ui.PRINTED_PIN
    rec = json.loads((base / "deneme_kaydi.json").read_text(encoding="utf-8"))
    rec.update(print_nozzle_mm=0.4, print_layer_mm=0.2, print_walls=3, print_infill_fraction=1.0,
               print_slicer="Bambu Studio", pin_print_orientation="dik", pin_variant_mm=3.9, pin_diameter_a_mm=3.92,
               insertion_fit="akıcı", clip_installs=True, clip_retains=True, rotation_free=True,
               open_stop_seats=True, cycle_count=10)
    rec.update(over)
    assert fit.SCHEMA != rec["schema"]
    return json.dumps(rec, ensure_ascii=False)


F1S_KIT, R1_KIT = "F1S · ilk baskı", "F1S-R1 · sıradaki numune (stop kökü bağlı, basılmadı)"


def test_printed_pin_kit_is_shown_exported_and_its_trial_never_reaches_the_metal_design(fake):
    at = go(app(), PAGE)
    at.radio(key="proto_pp_kit").set_value(F1S_KIT).run()
    assert "Basılı pim gösterici" in " ".join(s.value for s in at.subheader) and "basılı pim gözlemi" in text(at)
    keys = {b.key for b in at.get("download_button")}
    assert {"proto_pp_zip", "proto_pp_template"} <= keys
    names = zipfile.ZipFile(io.BytesIO(prototype_ui._folder_zip(str(ROOT / prototype_ui.PRINTED_PIN), ""))).namelist()
    assert "F1S_printed_pin_demo/3mf/01A_kucuk_parcalar.3mf" in names and "F1S_printed_pin_demo/MONTAJ.md" in names
    at.text_area(key="proto_pp_text").set_value(_pp_record(cycle_count=None)).run()
    at.button(key="proto_pp_apply").click().run()
    assert "Deneme kaydı kullanılamadı" in text(at) and "cycle_count" in text(at)
    at.text_area(key="proto_pp_text").set_value(_pp_record(print_material_family="ASA")).run()
    at.button(key="proto_pp_apply").click().run()
    assert not at.exception and "basılı pim gözlemi (metal referans değil)" in text(at)
    assert "metal pim için doğrudan kanıt: hayır" in text(at) and "ASA" in text(at)
    assert "_proto_fit_record" not in at.session_state and "Ölçüm kaydı uygulanıyor" not in text(at)
    at.text_area(key="proto_pp_text").set_value(_pp_record(print_material_family="ASA", cycle_count=11)).run()
    assert "Kayıt metni değişti" in text(at) and "metal referans değil" not in text(at)   # no stale observation
    at.button(key="proto_build").click().run()
    c = at.session_state["_proto_build"]["result"]["design"].connection
    assert c.measured_axial_play_mm is None and c.play_record_sha256 is None       # the metal design is untouched
    at.text_area(key="proto_pp_text").set_value(prototype_ui.fit.SCHEMA).run()
    at.button(key="proto_pp_apply").click().run()                     # a failed paste drops the earlier observation
    assert "Deneme kaydı kullanılamadı" in text(at) and "metal referans değil" not in text(at)


def test_r1_kit_is_the_default_with_its_own_identity_and_the_confirmed_pin_configuration(fake):
    at = go(app(), PAGE)
    kits = {name: json.loads((ROOT / path / "predictions.json").read_text(encoding="utf-8"))
            for name, path in prototype_ui.PRINTED_PIN_KITS.items()}
    assert list(kits) == [R1_KIT, F1S_KIT] and at.radio(key="proto_pp_kit").value == R1_KIT
    r1, f1s = kits[R1_KIT]["kit_design_sha256"], kits[F1S_KIT]["kit_design_sha256"]
    t = text(at)
    assert r1 != f1s and f"Paket {r1[:12]}" in t and f"Paket {f1s[:12]}" not in t
    assert "yalnız `3mf/01B_mafsal_cifti.3mf`" in t
    # R1 has no physical observation of its own; the pin choice comes from the first kit's owner report
    assert "Bu kit için fiziksel gözlem yok" in t and f1s[:12] in t and "aktarılmaz" in t
    assert "Ø3,80: takılıyor ve elle dönüyor" in t and "Ø4,00: girmedi" in t and "Ø3,90: doğrulanmadı" in t
    rows = {r["Bileşen"]: r["Değer"] for df in at.dataframe for r in df.value.to_dict("records") if "Bileşen" in r}
    start = next(v for k, v in rows.items() if k.startswith("Başlangıç yapılandırması: Ø3,80"))
    assert "0,40 mm" in start and "ölçülmedi" in start
    # nominal clearance and contact under rocking are two separate statements
    nominal, rocking = rows["Katlanma: nominal (sallanma yok)"], rows["Katlanma: tam sallanmada (geometrik beklenti)"]
    assert "0,48 mm" in nominal and "temas yok" in nominal and "temas beklenir" not in nominal
    assert "Ø3,80" in rocking and "-1,42" in rocking and "-0,87" in rocking and "temas beklenir" in rocking
    assert "açıklık kabulü değil" in rocking
    zipped = zipfile.ZipFile(io.BytesIO(prototype_ui._folder_zip(str(ROOT / prototype_ui.PRINTED_PIN_KITS[R1_KIT]), ""))).namelist()
    assert "F1S_R1_printed_pin_demo/3mf/01B_mafsal_cifti.3mf" in zipped and "F1S_R1_printed_pin_demo/SHA256SUMS" in zipped
    assert {"proto_pp_zip", "proto_pp_template"} <= {b.key for b in at.get("download_button")}
    # a record of the first kit is refused on the R1 kit: observations do not move between kits
    at.text_area(key="proto_pp_text").set_value(_pp_record(print_material_family="ASA")).run()
    at.button(key="proto_pp_apply").click().run()
    assert "Deneme kaydı kullanılamadı" in text(at) and "metal referans değil" not in text(at)
    # shown on its own kit, and hidden again when the page goes back to R1
    at.radio(key="proto_pp_kit").set_value(F1S_KIT).run()
    assert f"Paket {f1s[:12]}" in text(at) and "Bu kitin ilk baskısı" in text(at) and "sahip bildirimi" in text(at)
    assert "İlk baskı: `3mf/01A_kucuk_parcalar.3mf`" in text(at)
    at.button(key="proto_pp_apply").click().run()
    assert "basılı pim gözlemi (metal referans değil)" in text(at)
    at.radio(key="proto_pp_kit").set_value(R1_KIT).run()
    assert "metal referans değil" not in text(at) and "başka bir kite ait" in text(at)


def test_owner_report_is_ignored_when_it_is_missing_or_malformed(tmp_path):
    assert prototype_ui._owner_report(ROOT)["confirmed_pin_mm"] == 3.8
    assert prototype_ui._owner_report(tmp_path) is None
    f = tmp_path / prototype_ui.FIRST_PRINT
    f.parent.mkdir(parents=True)
    good = json.loads((ROOT / prototype_ui.FIRST_PRINT).read_text(encoding="utf-8"))
    for bad in ({**good, "schema": "x"}, {**good, "confirmed_pin_mm": 4.0}, {**good, "pins": {"3.80": "great"}},
                {k: v for k, v in good.items() if k != "kit_design_sha256"},
                {k: v for k, v in good.items() if k != "reported"}, {**good, "kit_design_name": ""}):
        f.write_text(json.dumps(bad), encoding="utf-8")
        assert prototype_ui._owner_report(tmp_path) is None


def test_print_observation_is_qualitative_bound_to_its_joint_and_ignored_when_malformed(tmp_path, fake, monkeypatch):
    good = json.loads((ROOT / prototype_ui.CT4_PRINT).read_text(encoding="utf-8"))
    obs = prototype_ui._print_observation(ROOT)
    assert obs["joint_sha256"].startswith("3294b58688e6") and obs["physical_qualification"] is False
    # nothing measured or assumed about the process: every field is empty until the operator supplies it
    assert all(v is None for v in obs["measurements"].values()) and all(v is None for v in obs["process"].values())
    assert "not a brim" in obs["terms"]["supports"]
    assert prototype_ui._print_observation(tmp_path) is None
    f = tmp_path / "obs.json"
    monkeypatch.setattr(prototype_ui, "CT4_PRINT", f)
    for bad in ({**good, "schema": "x"}, {**good, "physical_qualification": True}, {**good, "joint_sha256": "abc"},
                {**good, "measurements": {**good["measurements"], "fold_reached_deg": 90}},
                {**good, "process": {**good["process"], "print_angle_deg": 45}}, {k: v for k, v in good.items() if k != "state"}):
        f.write_text(json.dumps(bad), encoding="utf-8")
        assert prototype_ui._print_observation(ROOT) is None
    # a record of another joint, or none: the page falls back to "no observation"; the reference kit never takes CT4's print
    f.write_text(json.dumps({**good, "joint_sha256": "0" * 64}), encoding="utf-8")
    t = text(go(app(), PAGE))
    assert "(bildirilmiş bir baskı yok)" in t and "elle açılıp katlandı" not in t
    monkeypatch.undo()
    at = go(app(), PAGE)
    at.radio(key="proto_cl_view").set_value(CT1_VIEW).run()
    assert "(bildirilmiş bir baskı yok)" in text(at) and "elle açılıp katlandı" not in text(at)


def test_printed_pin_build_shows_the_fold_playback_on_the_real_cad():
    pytest.importorskip("build123d")
    at = go(app(), PAGE)
    at.button(key="proto_pp_build").click().run(timeout=300)
    assert not at.exception and "Gösterici kurulamadı" not in text(at)
    spec = next(s for s in specs(at) if len(s.get("frames", [])) > 5)
    assert any("Distal" == tr.get("name") for tr in spec["data"])
    assert "Gösterilen pim: Ø3,80" in text(at)                 # the R1 kit with the pin the first print confirmed


CT2_VIEW, CT1_VIEW, ENGINEER_VIEW, COMPARE_VIEW = prototype_ui.CLEVIS_VIEWS
CT2_KIT, CT1_KIT = (ROOT / prototype_ui.CLEVIS_KITS[k]["kit"] for k in (CT2_VIEW, CT1_VIEW))
SEL = CT2_VIEW.split(" · ")[0]                      # the selected derivative's name, whichever it is
FE_ROW = "Temas SE taraması (aynı model, kendi referans yükü)"


def _cl_record(kit=CT2_KIT, trials=None, **over):
    """A filled record of a clevis kit: per-trial loads for the selected derivative (schema /2), the summary fields for
    the archived CT1."""
    rec = json.loads((kit / "deneme_kaydi.json").read_text(encoding="utf-8"))
    pred = json.loads((kit / "predictions.json").read_text(encoding="utf-8"))
    pins = pred["pin_diameters_mm"]
    rec.update(print_printer="Bambu Lab P1S", print_filament_product="Eco Smart Standard PLA", print_nozzle_mm=0.4,
               print_layer_mm=0.2, print_walls=3, print_infill_fraction=1.0, print_slicer="Bambu Studio",
               clevis_print_orientation="kenar üzerinde", pin_variant_mm=pins[1], pin_diameter_a_mm=pins[1] + 0.03,
               insertion_fit=prototype_ui.fit.FITS[2], clip_installs=True, clip_retains=True, rotation_free=True,
               open_stop_seats=True, fold_reached_deg=round(pred["fold"]["clear_to_deg"] - 2.0), cycle_count=50)
    if trials is not None:
        rec["load_trials"] = trials
    rec.update(over)
    return json.dumps(rec, ensure_ascii=False)


def _pull(pin, force, **over):
    return {"test": "çekme", "pin_type": pin, "pin_nominal_mm": {"basılı": 4.8, "metal": 5.0}.get(pin), "force_n": force,
            "residual_mm": 0.0, **over}


def _status_rows(at):
    return {r["Hesap"]: r for df in at.dataframe for r in df.value.to_dict("records") if "Hesap" in r}


def test_selected_derivative_is_the_default_kit_with_its_own_identity_evidence_and_downloads(fake):
    at = go(app(), PAGE)
    pred = json.loads((CT2_KIT / "predictions.json").read_text(encoding="utf-8"))
    kit = pred["kit_design_sha256"]
    assert at.radio(key="proto_cl_view").value == CT2_VIEW and list(prototype_ui.CLEVIS_VIEWS) == [CT2_VIEW, CT1_VIEW, ENGINEER_VIEW, COMPARE_VIEW]
    t = text(at)
    assert f"Paket {kit[:12]}" in t and f"mafsal {pred['joint_sha256'][:12]}" in t
    # one print of these parts is reported (video): shown as a qualitative observation, never as a trial or a qualification
    assert "(bildirilmiş bir baskı yok)" not in t and "basıldı, monte edildi ve elle açılıp katlandı" in t
    assert "Ölçüm yok" in t and "baskı altındaki destek" in t and "kenar eteği değil" in t and "deneme kaydı değildir" in t
    assert "izin verilen devir değildir" in t and "En düşük tarama tahmini" in t and "Temas çözümleri" in t
    assert "Temas çözümlerinden tarama" in t and "ağa bağlıdır" in t        # the contact solutions' own peak, wherever it lies
    assert "katman yönüne göre" in t and "beyan edilmiş değer yoktur" in t  # judged by material axis; no invented allowable
    # the page shows the later protocol of the issued parts, and says the parts did not change
    assert pred["protocol_revision"] == 2 and pred["issued_kit"]["kit_design_sha256"].startswith("b18c479d89c6")
    assert "geometri değişmedi" in t and f"yayımlanan {pred['issued_kit']['kit_design_sha256'][:12]}" in t
    status = _status_rows(at)
    assert status["Dilimleme"]["Durum"] != "tamam" and status["Fiziksel deneme"]["Durum"] != "tamam"      # pending stays visible
    rotor = status["Tam rotor taraması ve boşluklu katlanma sınırı"]
    assert rotor["Durum"] == "tamam" and "örtüşme yok" in rotor["Ayrıntı"] and "en az" in rotor["Ayrıntı"]
    fe = status["Sonlu eleman / temas (ANSYS MAPDL)"]
    assert fe["Durum"] == "tamam" and "yük durumu yakınsadı ve dengede" in fe["Ayrıntı"]
    rows = {r["Büyüklük"]: r["Değer"] for df in at.dataframe for r in df.value.to_dict("records") if "Değer" in r and "Büyüklük" in r}
    assert "taşan plaka yok" in rows["Açık yüzey"] and "değiştirilmemiş profil değildir" in rows["Açık yüzey"]
    assert "μ 0.3" in rows["Oturma kolu / pim sürtünmesi"] and "kanıtı değil" in rows["Tam rotor katlanması"]
    assert "engelleyen temas yok" in rows["Katlanma yolu (dil, kuyruk, pim ve klips dahil)"]
    assert "rotoru doğrulamaz" in rows["Numune ile rotor ayrımı"]
    cases = [r for df in at.dataframe for r in df.value.to_dict("records") if "Denge artığı (kuvvet / moment)" in r]
    assert len(cases) >= 8 and any(r["Pim"].startswith("PLA") for r in cases) and all(r["Sonuç"] for r in cases)
    assert any(" · " in r["Yöneten ölçüt ve yeri"] and "izin verilenin" in r["Yöneten ölçüt ve yeri"] for r in cases)
    assert all("Katman düzleminde çekme [MPa]" in r and "Katmanlar arası kayma [MPa]" in r for r in cases)
    steps = [r for df in at.dataframe for r in df.value.to_dict("records") if "Çözülmeyen pimler [mm]" in r]
    assert [r["Adım"] for r in steps] == ["çekme 40 N, basılı pim", "stop 6 N, basılı pim", "pim eksenine paralel 1 N, basılı pim",
                                         "çekme 80 N, metal pim"]                       # each largest step with its own pin
    assert "Metal pimli çözüm basılı pimli adımın yerine konmaz" in t
    assert {"proto_cl_zip", "proto_cl_template"} <= {b.key for b in at.get("download_button")}
    names = zipfile.ZipFile(io.BytesIO(prototype_ui._folder_zip(str(CT2_KIT), ""))).namelist()
    assert {f"{CT2_KIT.name}/3mf/01B_catal_ve_dil.3mf", f"{CT2_KIT.name}/DENEME_PROTOKOLU.md", f"{CT2_KIT.name}/SHA256SUMS"} <= set(names)


def test_load_trials_are_judged_by_their_own_pin_on_the_page_and_records_stay_with_their_kit(fake):
    at = go(app(), PAGE)
    # printed pin at 60 N: kept in the table, flagged; the same force with the metal pin: within the protocol
    at.text_area(key="proto_cl_text").set_value(_cl_record(trials=[_pull("basılı", 40.0), _pull("basılı", 60.0), _pull("metal", 60.0),
                                                                 _pull(None, 30.0)])).run()
    at.button(key="proto_cl_apply").click().run()
    t = text(at)
    assert not at.exception and "çatal–dil numune gözlemi (tasarıma uygulanmaz)" in t and "metal pim veya devir için kanıt: hayır" in t
    trials = [r for df in at.dataframe for r in df.value.to_dict("records") if "Deneme" in r and "Durum" in r]
    assert [r["Durum"] for r in trials] == ["uyarı yok", "sınır 40 N aşıldı", "uyarı yok", "pim türü bilinmiyor"]
    assert [r["Pim"] for r in trials] == ["basılı", "basılı", "metal", "bilinmiyor"]                 # nothing relabelled
    warned = " ".join(w.value for w in at.warning)
    assert "Deneme 2" in warned and "protokol sınırının (40 N) üstünde" in warned and "Deneme 4" in warned and "bilinmeyen donanım" in warned
    assert "_proto_fit_record" not in at.session_state
    at.text_area(key="proto_cl_text").set_value(_cl_record(trials=[_pull("basılı", 41.0)])).run()
    assert "Kayıt metni değişti" in text(at) and "çatal–dil numune gözlemi" not in text(at)       # no stale observation
    at.text_area(key="proto_cl_text").set_value(_cl_record(trials=[{"test": "çekme", "force_n": 20.0, "onay": True}])).run()
    at.button(key="proto_cl_apply").click().run()                     # a failed paste drops the earlier observation
    assert "Deneme kaydı kullanılamadı" in text(at) and "bilinmeyen alan" in text(at) and "çatal–dil numune gözlemi" not in text(at)
    # other kits: the printed-pin demonstrator's record and the archived CT1 record are refused here
    for other in (_pp_record(), _cl_record(CT1_KIT, load_test_pin="basılı PLA Ø3,8", tension_max_n=60.0, tension_residual_mm=0.0)):
        at.text_area(key="proto_cl_text").set_value(other).run()
        at.button(key="proto_cl_apply").click().run()
        assert "Deneme kaydı kullanılamadı" in text(at) and "çatal–dil numune gözlemi" not in text(at)
    # the archived CT1 kit is its own identity: its record is accepted there, and above the printed-pin step it is flagged
    at.radio(key="proto_cl_view").set_value(CT1_VIEW).run()
    ct1 = json.loads((CT1_KIT / "predictions.json").read_text(encoding="utf-8"))
    assert f"Paket {ct1['kit_design_sha256'][:12]}" in text(at) and "Temas çözümleri" not in text(at)
    assert "yakınsamış çözüm" in _status_rows(at)["Sonlu eleman / temas (ANSYS MAPDL)"]["Ayrıntı"]
    assert "Düzeltme (2026-11-27)" in text(at) and "boşluksuz" in text(at)      # the archived figure is shown with its correction
    at.button(key="proto_cl_apply").click().run()
    assert "çatal–dil numune gözlemi" in text(at) and "pim türü doğrulanamıyor" in " ".join(w.value for w in at.warning)
    at.radio(key="proto_cl_view").set_value(CT2_VIEW).run()
    assert "çatal–dil numune gözlemi" not in text(at) and "başka bir kite ait" in text(at)
    at.text_area(key="proto_pp_text").set_value(_cl_record(trials=[])).run()
    at.button(key="proto_pp_apply").click().run()
    assert "metal referans değil" not in text(at)                    # and a clevis record is not a printed-pin record


def _load(test, force, **over):
    return {"test": test, "pin_type": "basılı", "pin_nominal_mm": 4.8, "force_n": force, **over}


def test_changed_arms_and_directions_are_flagged_on_the_page_and_every_observation_is_kept(fake):
    """A stop or pin-axis load acts as a moment about the pin: 6 N at 100 mm is 2.5 times the protocol's 6 N at the tab."""
    at = go(app(), PAGE)
    lever = json.loads((CT2_KIT / "predictions.json").read_text(encoding="utf-8"))["geometry"]["tab_lever_mm"]
    trials = [_load("stop", 6.0, lever_mm=lever, stop_held=True), _load("stop", 6.0, lever_mm=100.0, stop_held=True),
              _load("pim ekseni", 1.0, lever_mm=100.0, deflection_mm=2.0), _load("pim ekseni", 1.0, deflection_mm=1.2),
              _load("stop", 2.0, lever_mm=lever, off_axis_deg=30.0, stop_held=True),
              _load("pim ekseni", 0.5, lever_mm=lever, deflection_mm=0.6, fixture="pim başı üstte, ağırlık asıldı",
                    readings=[[0.0, 0.0], [0.25, 0.3], [0.5, 0.6], [0.25, 0.35], [0.0, 0.02]]),
              _pull("basılı", 40.0, off_axis_deg=15.0)]
    at.text_area(key="proto_cl_text").set_value(_cl_record(trials=trials)).run()
    at.button(key="proto_cl_apply").click().run()
    rows = [r for df in at.dataframe for r in df.value.to_dict("records") if "Deneme" in r and "Durum" in r]
    assert not at.exception and len(rows) == len(trials)              # every observation stays in the table
    state = [r["Durum"] for r in rows]
    assert state[0] == "uyarı yok" and state[1] == "moment sınırı aşıldı" == state[2] and state[3] == "kol yazılmadı"
    assert state[4] == "yük yönü protokolden sapmış" and state[5] == "uyarı yok" and state[6] == "çekme hattı sapmış"
    assert rows[1]["Moment [N·mm]"] == "600,0" and rows[2]["Moment [N·mm]"] == "100,0" and rows[6]["Moment [N·mm]"] == "—"
    assert "kol varsayıldı" in rows[3]["Moment [N·mm]"] and rows[5]["Okuma sayısı"] == 5
    warned = " ".join(w.value for w in at.warning)
    assert "Deneme 2" in warned and "6 N × 100,0 mm = 600,0 N·mm" in warned and "Deneme 3" in warned and "moment doğrulanamadı" in warned
    assert "30° sapmış" in warned and "yanal bileşen" in warned and "Deneme 1 (" not in warned and "Deneme 6 (" not in warned
    # a malformed reading is a refused record, not a silently dropped point
    at.text_area(key="proto_cl_text").set_value(_cl_record(trials=[_load("pim ekseni", 0.5, lever_mm=lever, readings=[[0.25, "0,3"]])])).run()
    at.button(key="proto_cl_apply").click().run()
    assert "Deneme kaydı kullanılamadı" in text(at) and "çatal–dil numune gözlemi" not in text(at)
    # a record written for the kit as first issued is that kit's: it is not judged against this protocol
    issued = json.loads((CT2_KIT.with_name(CT2_KIT.name[:-3]) / "deneme_kaydi.json").read_text(encoding="utf-8"))
    current = json.loads(_cl_record(trials=[]))
    stale = {**current, "kit_design_sha256": issued["kit_design_sha256"]}
    assert stale != current
    at.text_area(key="proto_cl_text").set_value(json.dumps(stale, ensure_ascii=False)).run()
    at.button(key="proto_cl_apply").click().run()
    assert "Deneme kaydı kullanılamadı" in text(at) and "çatal–dil numune gözlemi" not in text(at)


def test_a_kit_without_its_contact_solutions_shows_no_superseded_first_model_figure(fake, monkeypatch, tmp_path):
    _moved(monkeypatch, CT2_VIEW, fe=tmp_path / "missing.json")
    at = go(app(), PAGE)
    t = text(at)
    assert not at.exception and "En düşük tarama tahmini" in t                       # the hand rows are still shown
    assert "en büyük asal gerilme" not in t and "SE tepe gerilmesi" not in t and "Temas çözümlerinden tarama" not in t
    assert _status_rows(at)["Sonlu eleman / temas (ANSYS MAPDL)"]["Durum"] != "tamam"


def test_no_strength_verdict_between_two_joints_when_one_screening_lacks_its_combined_case(fake, monkeypatch, tmp_path):
    fe = json.loads((ROOT / prototype_ui.CLEVIS_KITS[CT1_VIEW]["fe_cases"]).read_text(encoding="utf-8"))
    del fe["runs"]["combined_ref"]
    (tmp_path / "fe_cases.json").write_text(json.dumps(fe), encoding="utf-8")
    at = go(app(), PAGE)
    at.radio(key="proto_cl_view").set_value(COMPARE_VIEW).run()
    assert not at.exception and "Bu taramaya göre" in text(at)                      # both complete: the verdict is stated
    _moved(monkeypatch, CT1_VIEW, fe_cases=tmp_path / "fe_cases.json")
    at = go(app(), PAGE)
    at.radio(key="proto_cl_view").set_value(COMPARE_VIEW).run()
    cmp_rows = {r["Büyüklük"]: r for df in at.dataframe for r in df.value.to_dict("records") if "F1S-R1" in r}
    assert not at.exception and "yalnız çekme" in cmp_rows[FE_ROW]["CT1"] and "Bu taramaya göre" not in text(at)


def test_engineer_concept_and_comparison_keep_four_identities_and_offer_no_kit(fake):
    at = go(app(), PAGE)
    at.radio(key="proto_cl_view").set_value(ENGINEER_VIEW).run()
    t = text(at)
    assert not at.exception and "FoldableTest.f3d" in t and "kit, indirme ve fiziksel gözlem yoktur" in t
    assert not {"proto_cl_zip", "proto_cl_template"} & {b.key for b in at.get("download_button")}
    assert "proto_cl_build" not in {b.key for b in at.button}
    rows = {r["Büyüklük"]: r["Değer"] for df in at.dataframe for r in df.value.to_dict("records") if "Değer" in r and "Büyüklük" in r}
    assert "geri yönü kapatıyor" in rows["Geri katlanma"] and "ayıran yönde" in rows["Merkezkaç momenti (6000 dev/dk)"]
    at.radio(key="proto_cl_view").set_value(COMPARE_VIEW).run()
    assert not at.exception and "Ayrı kimlikler" in text(at)
    cmp_rows = {r["Büyüklük"]: r for df in at.dataframe for r in df.value.to_dict("records") if "F1S-R1" in r}
    assert set(cmp_rows["Kanıt"]) == {"Büyüklük", SEL, "CT1", "F1S-R1", "Mühendisin özgün konsepti"}
    assert "ani basamak yok" in cmp_rows["Açık yüzey"][SEL] and "taşar" in cmp_rows["Açık yüzey"]["CT1"]
    # both joints' contact solutions come from the same model; the others were not solved with it and say so
    assert all("MPa" in cmp_rows[FE_ROW][c] and "dev/dk" in cmp_rows[FE_ROW][c] for c in (SEL, "CT1"))
    assert "çözülmedi" in cmp_rows[FE_ROW]["F1S-R1"] and "çözülmedi" in cmp_rows[FE_ROW]["Mühendisin özgün konsepti"]
    assert cmp_rows["Merkezkaç stopa oturtuyor mu"]["Mühendisin özgün konsepti"].startswith("hayır")
    lever = lambda c: float(cmp_rows["Oturma kolu e = M/P (μ = 0,3 sürtünme koluna oranı)"][c].split(" mm")[0].replace(",", "."))   # noqa: E731
    assert lever(SEL) > 2.5 * lever("CT1") and "geri 140" in cmp_rows["Katlanma (tam rotor, katı tarama)"]["F1S-R1"]
    assert "boşlukla en az" in cmp_rows["Katlanma (tam rotor, katı tarama)"][SEL]


def _moved(monkeypatch, view, **paths):
    kits = {k: dict(v) for k, v in prototype_ui.CLEVIS_KITS.items()}
    kits[view].update(paths)
    monkeypatch.setattr(prototype_ui, "CLEVIS_KITS", kits)


def test_clevis_section_survives_missing_or_partial_files_and_a_failed_build_is_an_error(fake, monkeypatch, tmp_path):
    (tmp_path / "fe_cases.json").write_text(json.dumps({"geometry": {"kit_sha256": json.loads((CT2_KIT / "predictions.json").read_text(
        encoding="utf-8"))["joint_sha256"]}, "runs": {"pull80": {"error": "no licence"}, "stop": "junk", "flap": {"converged": True}}}), encoding="utf-8")
    _moved(monkeypatch, CT2_VIEW, study=tmp_path / "none.json", fe=tmp_path / "fe_cases.json")   # no study, FE without a solution
    monkeypatch.setattr(prototype_ui.clevis_kit, "kit_identity", lambda d, spec, protocol=None: "0" * 64)
    at = go(app(), PAGE)
    assert not at.exception
    status = _status_rows(at)
    assert status["Sonlu eleman / temas (ANSYS MAPDL)"]["Durum"] != "tamam" and status["Tam rotor taraması ve boşluklu katlanma sınırı"]["Durum"] != "tamam"
    cases = {r["Durum"]: r["Sonuç"] for df in at.dataframe for r in df.value.to_dict("records") if "Denge artığı (kuvvet / moment)" in r}
    assert cases["pull80"].startswith("çözüm yok") and cases["flap"].startswith("SAYILMAZ")        # failed and unbalanced runs stay visible
    assert "ÇÖZÜLMEDİ" in status["Sonlu eleman / temas (ANSYS MAPDL)"]["Ayrıntı"]
    at.button(key="proto_cl_build").click().run()                      # the package no longer matches the code
    assert "Numune kurulamadı veya taranamadı" in text(at) and not at.get("plotly_chart")
    at.radio(key="proto_cl_view").set_value(COMPARE_VIEW).run()
    assert not at.exception and f"{SEL}: çalışma dosyası" in text(at)  # the derivative's column is withheld, CT1's is shown
    cmp_rows = [r for df in at.dataframe for r in df.value.to_dict("records") if "F1S-R1" in r]
    assert cmp_rows and SEL not in cmp_rows[0] and "CT1" in cmp_rows[0]


def test_clevis_study_and_fe_of_another_joint_are_not_shown_and_malformed_files_never_crash(fake, monkeypatch, tmp_path):
    where = prototype_ui.CLEVIS_KITS[CT2_VIEW]
    study = json.loads((ROOT / where["study"]).read_text(encoding="utf-8"))
    study["selected"]["identity"] = "0" * 64                       # e.g. the package was regenerated, the study was not
    (tmp_path / "study.json").write_text(json.dumps(study), encoding="utf-8")
    fe = json.loads((ROOT / where["fe"]).read_text(encoding="utf-8"))
    fe["geometry"]["kit_sha256"] = "1" * 64
    (tmp_path / "fe.json").write_text(json.dumps(fe), encoding="utf-8")
    _moved(monkeypatch, CT2_VIEW, study=tmp_path / "study.json", fe=tmp_path / "fe.json")
    at = go(app(), PAGE)
    t = text(at)
    assert not at.exception and "Çalışma dosyası bu paketin mafsal kimliğine ait değil" in t
    assert "Sonlu eleman sonuçları bu paketin mafsal kimliğine ait değil" in t and "En düşük tarama tahmini" not in t
    assert "Temas çözümlerinden tarama" not in t
    assert "Temas çözümleri" not in t and not any("Devir [dev/dk]" in r for df in at.dataframe for r in df.value.to_dict("records"))
    status = _status_rows(at)
    assert status["Sonlu eleman / temas (ANSYS MAPDL)"]["Durum"] != "tamam" and status["Tam rotor taraması ve boşluklu katlanma sınırı"]["Durum"] != "tamam"
    # a study of this joint with missing blocks, and an engineer file with missing fields: a warning, no traceback
    study["selected"] = {"identity": json.loads((CT2_KIT / "predictions.json").read_text(encoding="utf-8"))["joint_sha256"],
                         "rotor_sweep": {"clear": False, "failed_poses_deg": [40.0]},
                         "play_limit": {"nominal": {"clear_to_deg": None}}, "fe_screening": {"rpm_screening": None}}
    (tmp_path / "study.json").write_text(json.dumps(study), encoding="utf-8")
    eng = tmp_path / "eng"
    eng.mkdir()
    (eng / "alternative_clevis.json").write_text(json.dumps({"fold": {"backward_first_overlap_deg": None}, "outer": {}, "geometry": {}}),
                                                 encoding="utf-8")
    monkeypatch.setattr(prototype_ui, "ENGINEER", eng)
    for view in (COMPARE_VIEW, ENGINEER_VIEW, CT2_VIEW):
        at.radio(key="proto_cl_view").set_value(view).run()
        assert not at.exception, view
        if view != CT2_VIEW:
            assert "verisi eksik veya bozuk" in text(at), view
    rotor = _status_rows(at)["Tam rotor taraması ve boşluklu katlanma sınırı"]
    assert rotor["Durum"] != "tamam" and "açık sayılmaz" in rotor["Ayrıntı"]


def test_clevis_build_shows_the_fold_playback_on_the_real_cad():
    pytest.importorskip("build123d")
    at = go(app(), PAGE)
    at.button(key="proto_cl_build").click().run(timeout=1800)
    assert not at.exception and "Numune kurulamadı" not in text(at)
    spec = next(s for s in specs(at) if len(s.get("frames", [])) > 5)
    assert any("Dil (dış kanat)" == tr.get("name") for tr in spec["data"])
    assert "Bu oturumda taranan" in text(at) and "stop devrede" in text(at)


def test_clevis_evidence_without_an_identity_is_never_bound_and_a_zero_in_the_data_is_a_notice(tmp_path):
    (tmp_path / "study.json").write_text(json.dumps({"selected": {"sweep": {"clear_to_deg": 90.0}}}), encoding="utf-8")   # no identity
    (tmp_path / "fe.json").write_text(json.dumps({"geometry": {}, "runs": {}}), encoding="utf-8")
    where = {"kit": tmp_path / "no_kit", "study": tmp_path / "study.json", "fe": tmp_path / "fe.json"}     # no predictions.json either
    assert prototype_ui._cl_bound(tmp_path, where) is None and prototype_ui._cl_fe_bound(tmp_path, where) is None
    prototype_ui._cl_guard(lambda root: 1.0 / 0.0)(tmp_path)          # e.g. a zero pin force in a study file: no traceback


# ------------------------------------------------------------------------------------------- full-rotor candidates
FR = ROOT / prototype_ui.FULL_ROTOR


def _fr_tables(at):
    return [df.value.to_dict("records") for df in at.dataframe if "Aday" in df.value.columns]


def test_full_rotor_candidate_states_its_dimensions_and_screens_only_on_request(fake):
    at = go(app(), PAGE)
    t = text(at)
    assert "her ailede başka bir ölçüdür" in t and "her aday yeni bir kimliktir" in t
    assert any("Tam rotor adayı" in h.value for h in at.subheader)
    # family A by default: 13 in is the diameter; nothing is screened until the button is pressed
    assert at.selectbox(key="proto_fr_family").value == "A" and "D = 330,2 mm" in t and "tarama henüz çalıştırılmadı" in t
    assert not _fr_tables(at)
    at.selectbox(key="proto_fr_family").set_value("B").run()
    at.selectbox(key="proto_fr_fraction").set_value(0.70).run()
    at.selectbox(key="proto_fr_hardware").set_value("interface").run()
    assert "D = 660,4 mm" in text(at) and "h = 231,1 mm" in text(at)
    at.button(key="proto_fr_run").click().run()
    rows = _fr_tables(at)[0]
    assert [r["Aday"] for r in rows] == [f"B-h{0.01 * x * 330.2:.0f}-interface" for x in (50, 55, 60, 65, 70, 75, 80)]
    mine = next(r for r in rows if r["Aday"] == "B-h231-interface")
    assert mine["Seçili"] == "●" and mine["Eleme nedeni"] == "—" and float(mine["Devir [dev/dk]"]) == pytest.approx(2004, abs=3)
    assert any(r["Eleme nedeni"] != "—" for r in rows)                  # excluded candidates stay in the table with the reason
    assert "izin verilen devir değildir" in text(at)
    # a changed input makes the shown study stale: hidden, never relabelled
    at.selectbox(key="proto_fr_hardware").set_value("scaled").run()
    assert not _fr_tables(at) and "Girdiler değişti" in text(at)


def test_full_rotor_family_d_needs_its_length_origin_and_uncovered_rotors_get_no_load(fake):
    at = go(app(), PAGE)
    at.selectbox(key="proto_fr_family").set_value("D").run()
    assert "nereden ölçüldüğü" in text(at) and at.button(key="proto_fr_run").disabled
    at.radio(key="proto_fr_origin").set_value("hub_edge").run()
    assert "göbek kenarından" in text(at) and not at.button(key="proto_fr_run").disabled
    at.button(key="proto_fr_run").click().run()
    rows = _fr_tables(at)[0]
    # no equal-thrust speed inside the polar data for these rotors: no load is computed, and it is said, not zeroed
    assert all(r["Devir [dev/dk]"] == "kapsam dışı" and r["Merkezkaç [N]"] == "—" for r in rows)
    assert all("eşit itki devri" in r["Eleme nedeni"] for r in rows) and len({r["Aday"] for r in rows}) == len(rows)
    assert sum(r["Seçili"] == "●" for r in rows) == 1                   # names are unique where h is the same for the whole family


def test_full_rotor_solid_results_and_download_belong_to_the_selected_identity(fake, tmp_path, monkeypatch):
    stored = json.loads((FR / "candidates/B-h231-interface/candidate.json").read_text(encoding="utf-8"))
    at = go(app(), PAGE)
    assert "katı model sonucu yok" in text(at)                          # family A default: no solid record of that candidate
    at.selectbox(key="proto_fr_family").set_value("B").run()
    at.selectbox(key="proto_fr_fraction").set_value(0.70).run()
    at.selectbox(key="proto_fr_hardware").set_value("interface").run()
    t = text(at)
    assert f"kimlik {stored['identity'][:12]}" in t and "Katı modelden" in t and "katı model sonucu yok" not in t
    assert any(b.key == "proto_fr_json" for b in at.get("download_button"))
    assert prototype_ui._fr_download_name(stored) == f"B-h231-interface_{stored['identity'][:12]}.json"
    # a record whose identity is not the selected candidate's is not shown
    copy = tmp_path / "full_rotor"
    (copy / "candidates/B-h231-interface").mkdir(parents=True)
    (copy / "families.json").write_text((FR / "families.json").read_text(encoding="utf-8"), encoding="utf-8")
    (copy / "candidates/B-h231-interface/candidate.json").write_text(json.dumps({**stored, "identity": "0" * 64}), encoding="utf-8")
    monkeypatch.setattr(prototype_ui, "FULL_ROTOR", copy)
    at = go(app(), PAGE)
    at.selectbox(key="proto_fr_family").set_value("B").run()
    at.selectbox(key="proto_fr_fraction").set_value(0.70).run()
    at.selectbox(key="proto_fr_hardware").set_value("interface").run()
    assert "başka bir adaya ait" in text(at) and "Katı modelden" not in text(at)
    # a record computed at another speed than the study's current equal-thrust speed is not shown either; nor a wrong-shaped file
    for bad, said in (({**stored, "aero": {**stored["aero"], "rpm": stored["aero"]["rpm"] + 5.0}}, "güncel eşit itki devriyle"), ([1, 2], "başka bir adaya ait")):
        (copy / "candidates/B-h231-interface/candidate.json").write_text(json.dumps(bad), encoding="utf-8")
        at = go(app(), PAGE)
        at.selectbox(key="proto_fr_family").set_value("B").run()
        at.selectbox(key="proto_fr_fraction").set_value(0.70).run()
        at.selectbox(key="proto_fr_hardware").set_value("interface").run()
        assert not at.exception and said in text(at) and "Katı modelden" not in text(at)
    (copy / "families.json").write_text(json.dumps({"parents": [{"oops": 1}]}), encoding="utf-8")
    at = go(app(), PAGE)
    assert not at.exception and "bozuk veya eksik" in text(at)


RP = ROOT / "reports/prototype_13in_20261118/real_profile_20261202"


def _rp_tables(at, column):
    import pandas as pd
    out = []
    for d in at.dataframe:
        v = d.value
        rows = v.to_dict("records") if isinstance(v, pd.DataFrame) else list(v)
        if rows and column in rows[0]:
            out.append(rows)
    return out


def test_real_profile_section_keeps_parent_candidate_and_bound_apart(fake):
    at = go(app(), PAGE)
    t = text(at)
    assert any("Gerçek profil çalışması" in h.value for h in at.subheader)
    assert "üreticinin CAD'i değildir" in t and "dosya özeldir ve depoda yoktur" in t          # an equivalent reconstruction, private source
    assert "NACA2412 şablon kontrol dalı" in " ".join(h.value for h in at.subheader)             # the earlier study is named as the control
    parents = _rp_tables(at, "Eşit itki noktası (ana kanat)")[0]
    assert parents[0]["Rotor"].startswith("13 inç, kaynak") and any(r["Eşit itki noktası (ana kanat)"] == "hesaplanmadı" for r in parents)
    assert "yeterli motor torku" in t and "kök kesmesi" in t                                     # torque is not inferred from adjustable speed
    screened = _rp_tables(at, "Kaynak-türevi aday")[0]
    assert screened and all("/" in r["Çift: pim yolu / yüz yolu"] for r in screened)
    assert "Katlı boy / çap" not in screened[0]                     # a source-derived rotor's folded size gives its chord back: private
    # a built candidate: its own block names the parent, the candidate and the bound separately, and the hand rows as unverified
    built = at.selectbox(key="proto_rp_candidate")
    assert built.options and all((RP / "candidates" / n / "candidate.json").is_file() for n in built.options)
    source = next(n for n in built.options if n.startswith("SB-"))
    built.set_value(source).run()
    t = text(at)
    assert "kaynak" in t.lower() and "Doğrulanmış pay değildir" in t and "Modellenmeyenler" in t
    motion = [r for rows in _rp_tables(at, "Büyüklük") for r in rows if r["Büyüklük"] == "Katlı zarf (katılardan)"]
    assert motion and all("özel mühendislik paketinde" in r["Değer"] and "×" not in r["Değer"] for r in motion)
    reach = [r["Değer"] for rows in _rp_tables(at, "Büyüklük") for r in rows if r["Büyüklük"].startswith("Rotorun geri kalanı")]
    assert reach and all("erişim yarıçapı özel kayıtta" in v for v in reach)          # flags only: the reach is a blade part's extent
    assert {"Kalınlık oranı", "Yüzey sapması [mm]"}.isdisjoint(screened[0])           # beside the knuckle thickness they give chord and thickness
    aero = _rp_tables(at, "Katlanmayan ana kanat")[0]
    assert {"Aday (mafsal bölgesi kendi kesitleriyle)", "Modellenmeyenler için ek (mafsal açıklığı itkisiz + Cd = 1 varsayımı)"} <= set(aero[0])
    assert any(b.key == "proto_rp_json" for b in at.get("download_button"))
    assert {b.key for b in at.get("download_button")} >= {"proto_rp_3mf_0", "proto_rp_3mf_1"}    # the saved slicer projects, hash-checked
    assert not at.exception


def test_real_profile_downloads_and_records_fail_closed(fake, tmp_path, monkeypatch):
    import shutil
    copy = tmp_path / "real_profile"
    (copy / "process_reference_ct4").mkdir(parents=True)
    for name in ("source_geometry.json", "families_source.json"):
        shutil.copy(RP / name, copy / name)
    shutil.copy(RP / "process_reference_ct4/manifest.json", copy / "process_reference_ct4/manifest.json")
    shutil.copy(RP / "process_reference_ct4/CT4_01A_process_reference.3mf", copy / "process_reference_ct4/CT4_01A_process_reference.3mf")
    (copy / "process_reference_ct4/CT4_01B_process_reference.3mf").write_bytes(b"not the delivered project")
    name = next(p.parent.name for p in (RP / "candidates").glob("SB-*/candidate.json"))
    rec = json.loads((RP / "candidates" / name / "candidate.json").read_text(encoding="utf-8"))
    (copy / "candidates" / name).mkdir(parents=True)
    (copy / "candidates" / name / "candidate.json").write_text(json.dumps({**rec, "identity": {**rec["identity"], "name": "another"}}), encoding="utf-8")
    monkeypatch.setattr(prototype_ui, "REAL_PROFILE", copy)
    at = go(app(), PAGE)
    t = text(at)
    assert not at.exception and "kayıtlı özetle uyuşmuyor" in t and "başka bir adaya ait" in t
    keys = {b.key for b in at.get("download_button")}
    assert "proto_rp_3mf_1" in keys and "proto_rp_3mf_0" not in keys and "proto_rp_json" not in keys   # only the file that matches its hash
    (copy / "families_source.json").write_text(json.dumps({"targets": []}), encoding="utf-8")
    at = go(app(), PAGE)
    assert not at.exception and "bozuk veya eksik" in text(at)
    (copy / "source_geometry.json").unlink()
    at = go(app(), PAGE)
    assert not at.exception and "kayıtları bulunamadı" in text(at)


def test_real_profile_contact_summary_is_bound_to_its_candidate_and_a_row_without_a_verdict_is_not_inside(fake, tmp_path, monkeypatch):
    import shutil
    name = "B-h231-interface"
    copy = tmp_path / "real_profile"
    (copy / "candidates" / name).mkdir(parents=True)
    shutil.copy(RP / "source_geometry.json", copy / "source_geometry.json")
    shutil.copy(RP / "candidates" / name / "candidate.json", copy / "candidates" / name / "candidate.json")
    study = json.loads((RP / "families_source.json").read_text(encoding="utf-8"))
    inside = sum(1 for c in study["candidates"] if not c["reasons"] and not c.get("reasons_load"))
    study["candidates"].append({k: v for k, v in study["candidates"][0].items() if k not in ("reasons", "reasons_load")})
    (copy / "families_source.json").write_text(json.dumps(study), encoding="utf-8")
    fe = json.loads((RP / "candidates" / name / "fe_summary.json").read_text(encoding="utf-8"))
    target = copy / "candidates" / name / "fe_summary.json"
    monkeypatch.setattr(prototype_ui, "REAL_PROFILE", copy)
    column = "Ağ çalışması (bu yük durumu)"
    for stale in ({**fe, "joint_sha256": "0" * 64},                                            # another joint
                  {**fe, "reference_loads": {**fe["reference_loads"], "pin_force_n": 1.1 * fe["reference_loads"]["pin_force_n"]}}):   # another load
        target.write_text(json.dumps(stale), encoding="utf-8")
        at = go(app(), PAGE)
        assert not at.exception and "eşleşmiyor: gösterilmedi" in text(at) and not _rp_tables(at, column)
    assert f"{inside} tanesi gerekli koşulları" in text(at)         # the row without its reasons is not counted as inside
    target.write_text(json.dumps(fe), encoding="utf-8")
    at = go(app(), PAGE)
    rows = _rp_tables(at, column)
    assert not at.exception and rows and all(r[column] for r in rows[0]) and "eşleşmiyor: gösterilmedi" not in text(at)
    said = "yük kulağı kord ekseni etrafında"                      # the stored combined runs applied more than the candidate's own couple
    assert said in text(at)
    own = abs(fe["reference_loads"]["pin_couple_nmm"])
    runs = [{**r, "applied": {**r["applied"], "couple_about_chord_axis_nmm": own}} if r.get("applied") else r for r in fe["runs"]]
    target.write_text(json.dumps({**fe, "runs": runs}), encoding="utf-8")
    at = go(app(), PAGE)
    no_pin = "pim için hüküm yok"                                   # a printed-pin run whose pin peak is the model's point support
    assert said not in text(at) and no_pin not in text(at)
    flagged = [{**r, "printed_pin": {"verdict": "none"}} if r["converged"] and r["pin"]["material"] == "pla" else r for r in fe["runs"]]
    target.write_text(json.dumps({**fe, "runs": flagged}), encoding="utf-8")
    at = go(app(), PAGE)
    cells = [r["Belirleyici ölçüt"] for r in _rp_tables(at, column)[0]]
    assert no_pin in text(at) and sum(no_pin in c for c in cells) == sum(1 for r in flagged if r.get("printed_pin"))


RL = ROOT / "reports/prototype_13in_20261118/rotor_loads_20261203"


def _rl_summary(**change):
    runs = [{"label": "rotor", "purpose": "rotor_equivalent", "usable": True, "reasons": [], "mesh": {"nodes": 88259},
             "utilisation": {"safety_factor": 2.0, "governing": {"criterion": "across_layer_tension", "zone": "cheek_hole", "mpa": 7.07, "allowable_mpa": 20.0,
                                                               "ratio_to_allowable": 0.354, "utilisation_with_safety_factor": 0.707}},
             "sharing": {"stop": {"force_n": [6.28, -3.77, 0.71]}}, "pin": {"material": "steel", "diameter_mm": 8.0}},
            # solved, but a load check failed: it carries a utilisation, and the page must not show it
            {"label": "rotor_slab", "purpose": "rotor_equivalent", "usable": False, "reasons": ["applied vs reacted: Mx"],
             "utilisation": {"governing": {"criterion": "in_plane_tension", "zone": "tail_root", "mpa": 13.4, "allowable_mpa": 40.0,
                                           "ratio_to_allowable": 0.335, "utilisation_with_safety_factor": 0.67}}, "sharing": {"stop": {"force_n": [6.9, -4.3, 0.5]}}}]
    doc = {"kind": "pyfoldable.prototype.contact_summary/3", "physical_qualification": False, "candidate": "SB-test", "variant": None, "safety_factor": 2.0,
           "reference_point": "candidate's own speed", "load_points": {"candidate's own speed": {"rpm": 1751.0, "wrench": [1.852, 85.39, 6.326, 247.658, 5.696, -257.548]}},
           "runs": runs, "mesh_studies": {"levels_are": "…", "rootlow: tail_root_low.s_in_plane_max": {"levels": ["rotor", "rotor_rootlow_300", "rotor_rootlow_150"],
                                          "values": [10.9, 22.5, 31.0], "verdict": "not converged", "why": "the last step is +37.8 %"},
                                          "rootlow: stop.force_n": {"levels": ["rotor", "rotor_rootlow_300", "rotor_rootlow_150"], "values": [7.4, 7.8, 7.3],
                                                                    "verdict": "converged", "why": "not a quantity the page judges"}}}
    return {**doc, **change}


def test_rotor_load_summaries_show_counted_and_refused_runs_and_never_a_foreign_record(fake, tmp_path, monkeypatch):
    folder = tmp_path / "rotor_loads" / "candidates" / "SB-test"
    folder.mkdir(parents=True)
    monkeypatch.setattr(prototype_ui, "ROTOR_LOADS", tmp_path / "rotor_loads")
    monkeypatch.setattr(prototype_ui, "SEAT_RETENTION", tmp_path / "none")       # the later record has tables of the same shape: not this test's
    heading = "Yük aktarımı, pim tutma ve kuyruk kökü"
    def shown(at):
        return any(heading in h.value for h in at.subheader)
    assert not shown(go(app(), PAGE))                                             # no record, no block
    (folder / "fe_summary.json").write_text(json.dumps(_rl_summary()), encoding="utf-8")
    at = go(app(), PAGE)
    t = text(at)
    assert shown(at) and "Fiziksel nitelik yok" in t
    rows = _rp_tables(at, "Sayılıyor mu")[0]
    assert [r["Koşu"] for r in rows] == ["rotor", "rotor_slab"]
    assert rows[0]["Sayılıyor mu"] == "evet" and rows[0]["Kullanım (güvenlik katsayılı)"] == "0,71"
    assert rows[1]["Sayılıyor mu"].startswith("HAYIR") and "Mx" in rows[1]["Sayılıyor mu"] and rows[1]["Kullanım (güvenlik katsayılı)"] == "—"
    assert "yakınsamadı" in t and "+37.8" in t                                    # the mesh verdict is said, with its reason
    assert "not a quantity the page judges" not in t and rows[1]["Stop kuvveti [N]"] == "—"   # no verdict on other series, no value for a refused run
    assert "1,85" in t and "-257,5" in t                                          # the six components of the reference load point
    for bad in (_rl_summary(kind="pyfoldable.prototype.contact_summary/2"), _rl_summary(physical_qualification=True)):
        (folder / "fe_summary.json").write_text(json.dumps(bad), encoding="utf-8")
        t = text(go(app(), PAGE))
        assert "gösterilmedi" in t and not _rp_tables(go(app(), PAGE), "Sayılıyor mu")


def test_the_seat_revision_shows_seat_alternatives_run_identities_and_every_mesh_verdict_on_its_own(fake, tmp_path, monkeypatch):
    base = tmp_path / "seat"
    folder = base / "candidates" / "SB-test"
    folder.mkdir(parents=True)
    monkeypatch.setattr(prototype_ui, "SEAT_RETENTION", base)
    monkeypatch.setattr(prototype_ui, "ROTOR_LOADS", tmp_path / "none")
    assert "Pim başı yuvası" not in " ".join(h.value for h in go(app(), PAGE).subheader)      # no record, no block
    side = lambda share, proud, thin: {"supported_share": share, "proud_inside_ring_mm3": proud, "mean_cheek_thinnest_wedge_mm": thin}   # noqa: E731
    alt = {"kind": "pyfoldable.prototype.seat_alternatives/1", "physical_qualification": False, "designs": {
        "as issued": {"elements": {"12 mm": {"plus_w": side(0.527, 6.662, 1.109), "minus_w": side(0.561, 6.568, 1.465)}}},
        "seat revision": {"elements": {"12 mm": {"plus_w": side(1.0, 0.0, 1.8), "minus_w": side(1.0, 0.0, 1.8)}}}}}
    (base / "seat_alternatives.json").write_text(json.dumps(alt), encoding="utf-8")
    s = _rl_summary()
    s["runs"][0]["identity"] = "stored physical-case identity"
    s["mesh_studies"]["contact: retain_head.pressure_max_mpa (nodal)"] = {"values": [12.0, 19.0, 31.0], "verdict": "not converged", "why": "the last step is +63.2 %"}
    s["mesh_studies"]["contact: one mesh three times"] = {"values": [1.0, 1.0, 1.0], "verdict": "not a refinement study", "why": "the levels are not distinct refinements"}
    s["mesh_studies"]["contact: two levels"] = {"values": [1.0, 1.1], "verdict": "insufficient levels", "why": "fewer than three"}
    (folder / "fe_summary.json").write_text(json.dumps(s), encoding="utf-8")
    at = go(app(), PAGE)
    assert any("Pim başı yuvası" in h.value for h in at.subheader) and any("Yuva revizyonunun temas çözümleri" in h.value for h in at.subheader)
    seats = _rp_tables(at, "Yuva")[0]
    assert [r["Desteklenen pay, +w / −w [%]"] for r in seats] == ["53 / 56", "100 / 100"]
    assert seats[0]["Halka içinde düzlemin üstünde kalan [mm³]"] == "6,66 / 6,57" and seats[1]["Halka altında en ince yanak [mm]"] == "1,80 / 1,80"
    runs = _rp_tables(at, "Kimlik")[0]
    assert [r["Kimlik"] for r in runs] == ["saklı", "—"] and runs[1]["Sayılıyor mu"].startswith("HAYIR") and runs[1]["Kullanım (güvenlik katsayılı)"] == "—"
    verdicts = {r["Büyüklük"]: r["Hüküm"] for r in _rp_tables(at, "Hüküm")[0]}
    assert verdicts == {"rootlow: tail_root_low.s_in_plane_max": "yakınsamadı", "rootlow: stop.force_n": "yakınsadı",
                        "contact: retain_head.pressure_max_mpa (nodal)": "yakınsamadı", "contact: one mesh three times": "inceltme çalışması değil"}
    assert "ayrı iddialardır" in text(at) and "Donanım geçicidir" in text(at)
    # the sampled travel as three separate statements, and an unresolved end never called clear
    motion = {"kind": "pyfoldable.prototype.played_motion/2", "physical_qualification": False, "name": "SB-test",
              "nominal_fold": {"clear_to_deg": 87.0, "first_contact_deg": 88.0},
              "played": {"poses_solved": 81, "poses_in_the_set": 81, "states_solved": 1476, "nominal_contact_deg": 87.25,
                         "a_whole_pose_set_clear": {"from_deg": 15.0, "to_deg": 86.0},
                         "b_passable_with_reduced_float": {"to_deg": 87.0}, "c_stopped_or_unresolved": {"binding_states": 0, "unresolved_states": 3}}}
    (folder / "motion.json").write_text(json.dumps(motion), encoding="utf-8")
    (base / "slicer_summary.json").write_text(json.dumps({"physical_qualification": False, "summary_text": "a **FUNCTIONAL-RISK** b **FUNCTIONAL-RISK**"}), encoding="utf-8")
    t = text(go(app(), PAGE))
    assert "87,00°'ye kadar temiz" in t and "15°–86°" in t and "çözülemeyen durum: 3" in t and "\"temiz\" sayılmaz" in t
    assert "87,25°'de temas" in t and "kusurlar işaretledi" in t and "tasarım taslağıdır" in t
    (folder / "motion.json").write_text(json.dumps({**motion, "physical_qualification": True}), encoding="utf-8")
    assert "87,00°'ye kadar temiz" not in text(go(app(), PAGE))                     # a record that claims qualification is not shown
    # a file that claims qualification is not shown
    (base / "seat_alternatives.json").write_text(json.dumps({**alt, "physical_qualification": True}), encoding="utf-8")
    assert not any("Pim başı yuvası" in h.value for h in go(app(), PAGE).subheader)


def test_the_kit_contact_table_shows_the_tension_over_every_zone_beside_the_earlier_zone_list():
    """The earlier zone list leaves the tongue's hole wall out; the table must not show its figure alone as governing."""
    import json

    fe = json.loads((ROOT / "reports/prototype_13in_20261118/ct4_test_readiness_20261127/fe_ct4/fe_cases.json").read_text(encoding="utf-8"))
    _, rows = prototype_ui._cl_fe_cases(fe)
    row = next(r for r in rows if r["Durum"] == "pla480_pull20")
    assert "yanak deliği" in row["Yöneten ölçüt ve yeri"] and "%10" in row["Yöneten ölçüt ve yeri"]          # 2.0 of 20 MPa by the zone list
    full = row["Tüm yapısal bölgelerde çekme (2026-12-05)"]
    assert "tongue_hole" in full and "%13" in full and "temas tepesi" in full                                # 2.66 of 20 MPa at the tongue hole
    assert all("Tüm yapısal bölgelerde çekme (2026-12-05)" in r for r in rows)
    note = prototype_ui._cl_scr_note(fe, {"run": "pla480_pull20"})                                           # beside every screening figure of the fixed list
    assert "Düzeltme (2026-12-05)" in note and "tongue_hole" in note and "%13" in note
    assert prototype_ui._cl_scr_note(fe, {"run": "no such run"}) == prototype_ui.SCREENING_CORRECTION
    assert all("değerlendirilmedi" not in r[prototype_ui.FULL_COVERAGE] for r in rows if r["Sonuç"] == "yakınsadı, dengede" and r["Pim"].startswith("PLA"))
    broken = json.loads(json.dumps(fe))
    del broken["runs"]["pla480_pull20"]["stress"]["tongue_hole"]["s_across_layers_max"]                      # incomplete data is never a pass
    _, rows = prototype_ui._cl_fe_cases(broken)
    assert "değerlendirilmedi" in next(r for r in rows if r["Durum"] == "pla480_pull20")["Tüm yapısal bölgelerde çekme (2026-12-05)"]
