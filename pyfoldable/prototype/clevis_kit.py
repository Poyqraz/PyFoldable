"""Operator package and trial record of the clevis/tongue short test joint (``clevis.specimen``).

A hand-assembled, hand-loaded specimen with a temporary printed pin. Its observations are **clevis-kit
observations**: they belong to this kit's identity, they are never applied to a design, and they are not evidence
for a metal pin, for a full blade or for any operating speed. Physical qualification: false.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

import numpy as np

from . import cad, clevis, fit, printed_pin as pp
from .design import PrototypeDesign, to_json

SCHEMA = "pyfoldable.prototype.clevis_trial/1"
EVIDENCE = "clevis_kit_observation"
PIN_DIAMETERS_MM = (3.7, 3.8, 3.9)                    # notches on the head rim: 0, 1, 2 (1 = 3.80 as in the F1S kit)
REFERENCE_RPM = 6000.0                                # reference case for the predictions, not a permitted speed
TENSION_STEPS_N = (20.0, 40.0)                        # with a printed pin (upright PLA: the pin is the weak part)
TENSION_STEPS_METAL_PIN_N = (60.0, 80.0)              # only with a metal Ø4 pin
STOP_STEPS_N = (1.0, 2.0, 4.0, 6.0)                   # at the load tab, toward the stop
FLAP_STEPS_N = (0.5, 1.0, 2.0)                        # at the load tab, along the pin axis
# chosen values, not model results: margins and thresholds of the acceptance table
JUDGEMENT = {"fold_margin_deg": 5.0, "end_play_margin_mm": 0.4, "play_growth_max_mm": 0.2, "tension_residual_max_mm": 0.1}

_P = fit.FIELDS
FIELDS = {
    "schema": ("text", None, True, "kayıt şeması"),
    "kit_design_sha256": ("text", None, True, "çatal–dil numune paketinin kimliği (predictions.json)"),
    **{k: _P[k] for k in ("print_printer", "print_material_family", "print_filament_product",
                          "print_filament_manufacturer", "print_filament_lot", "print_plate", "print_slicer",
                          "print_project_sha256", "print_nozzle_mm", "print_layer_mm", "print_walls",
                          "print_infill_fraction", "print_changes")},
    "clevis_print_orientation": ("text", None, True, "çatal parçasının gerçek baskı yönü (önerilen: hücum kenarı "
                                                     "yüzü tablada, yuva dikey)"),
    "pin_variant_mm": ("pin", None, True, "mafsalda kullanılan pimin CAD çapı [mm] (kafadaki çentik: 0 = 3,70; "
                                          "1 = 3,80; 2 = 3,90)"),
    "pin_diameter_a_mm": ("num", (1.0, 10.0), True, "kullanılan pimin taşıma bölgesinde ölçülen çapı [mm]"),
    "pin_diameter_b_mm": ("num", (1.0, 10.0), False, "aynı kesitte ilk ölçüme dik çap [mm] (ovallik)"),
    "other_pins_note": ("text", None, False, "diğer pim çeşitlerinin ölçülen çapı ve deliklere girip girmediği"),
    "knuckle_thickness_mm": ("num", (1.0, 30.0), False, "çatalın iki yanak dış yüzü arası ölçülen kalınlık [mm]"),
    "slot_width_mm": ("num", (0.5, 20.0), False, "yanaklar arası yuva genişliği [mm] (sentil veya kumpas iç çene)"),
    "tongue_thickness_mm": ("num", (0.5, 20.0), False, "dilin ölçülen kalınlığı [mm]"),
    "insertion_fit": ("fit", None, True, "pimin üç deliğe elle takılması: " + " / ".join(fit.FITS)),
    "clip_installs": ("bool", None, True, "klips kanala elle takıldı mı"),
    "clip_retains": ("bool", None, True, "deneme boyunca klips yerinde kaldı mı"),
    "rotation_free": ("bool", None, True, "dil tüm hareket boyunca elle takılmadan dönüyor mu"),
    "open_stop_seats": ("bool", None, True, "açık konumda stop kuyruğu duvarına oturuyor mu (geri yönde dönmüyor)"),
    "fold_reached_deg": ("num", (0.0, 180.0), True, "zorlamadan ulaşılan ileri katlanma açısı [°] (açıölçer)"),
    "fold_limit_contact": ("text", None, False, "katlanmayı sınırlayan temasın yeri"),
    "end_play_total_mm": ("num", (0.0, 3.0), False, "dilin yanaklar arasındaki toplam eksenel boşluğu [mm] (sentil)"),
    "rocking_at_tab_mm": ("num", (0.0, 10.0), False, "yük tırnağı deliğinde, pim eksenine paralel toplam serbest "
                                                     "oynama [mm] (yük yokken, iki yöne)"),
    "interference_observed": ("text", None, False, "hareket sırasında görülen temas/sürtünme yeri ve açısı"),
    "cycle_count": ("int", (0, 100000), True, "beyan edilen elle açma–katlama çevrimi sayısı"),
    "end_play_after_mm": ("num", (0.0, 3.0), False, "çevrimlerden sonra toplam eksenel boşluk [mm]"),
    "rocking_after_mm": ("num", (0.0, 10.0), False, "çevrimlerden sonra tırnak deliğindeki serbest oynama [mm]"),
    "load_test_pin": ("text", None, False, "yük denemesinde kullanılan pim: basılı (çapı) veya metal (türü ve çapı)"),
    "tension_max_n": ("num", (0.0, 500.0), False, "açıklık boyunca uygulanan en büyük çekme kuvveti [N]"),
    "tension_residual_mm": ("num", (0.0, 5.0), False, "yük kaldırıldıktan sonra iki delik arası kalıcı uzama [mm]"),
    "stop_max_n": ("num", (0.0, 100.0), False, "stopa doğru, tırnak deliğinden uygulanan en büyük kuvvet [N]"),
    "flap_deflection_note": ("text", None, False, "pim eksenine paralel yükte adım adım tırnak sehimi [N → mm]"),
    "load_test_note": ("text", None, False, "yük denemelerinde görülenler: ses, beyazlama, çatlak, kalıcı şekil"),
    "wear_observed": ("text", None, False, "çevrimlerden sonra aşınma, beyazlama, toz"),
    "damage_observed": ("text", None, False, "kırık, çatlak, katman ayrılması, eğilmiş pim"),
    "photos": ("text", None, False, "fotoğraf dosya adları"),
    "measurement_resolution_mm": ("num", (0.001, 0.5), False, "kullanılan ölçü aletinin çözünürlüğü [mm]"),
    "force_instrument": ("text", None, False, "kuvvet ölçeri ve çözünürlüğü (ör. el kantarı 0,01 kg)"),
    "notes": ("text", None, False, "serbest not"),
}


def template(pred: dict, prefill: dict | None = None) -> str:
    rec = {k: None for k in FIELDS}
    rec.update(schema=SCHEMA, kit_design_sha256=pred["kit_design_sha256"], notes="")
    rec.update({k: v for k, v in (prefill or {}).items() if k in FIELDS and v is not None})
    return json.dumps(rec, indent=1, ensure_ascii=False)


def parse(text: str, pred: dict) -> dict:
    """Validated record for this kit. A record of another kit is refused (the identity must match)."""
    return fit.parse(text, pred, fields=FIELDS, schema=SCHEMA)


def classify(rec: dict, pred: dict) -> dict:
    """What a record of this kit is: an observation of the hand-loaded specimen, shown beside the model's numbers.
    It is never applied to a design and never direct evidence for a metal pin or an operating speed."""
    f, g = pred["fold"], pred["geometry"]
    rows = [{"Büyüklük": "Kullanılan pim (CAD)", "Gözlem": f"Ø{pp._tr(rec['pin_variant_mm'])} mm",
             "Model": "Ø" + " / ".join(pp._tr(p) for p in pred["pin_diameters_mm"])},
            {"Büyüklük": "Ölçülen pim çapı", "Gözlem": f"{pp._tr(rec['pin_diameter_a_mm'])} mm", "Model": "—"},
            {"Büyüklük": "İleri katlanma", "Gözlem": f"{pp._tr(rec['fold_reached_deg'], 0)}°",
             "Model": f"{pp._tr(f['clear_to_deg'], 1)}° (katı model), {pp._tr(f['law_travel_deg'], 0)}° (yasa)"},
            {"Büyüklük": "Açık stop oturuyor", "Gözlem": "evet" if rec["open_stop_seats"] else "hayır", "Model": "evet"},
            {"Büyüklük": "Toplam eksenel boşluk", "Gözlem": "—" if rec.get("end_play_total_mm") is None else
             f"{pp._tr(rec['end_play_total_mm'])} mm", "Model": f"{pp._tr(g['end_play_total_mm'])} mm"},
            {"Büyüklük": "Tırnakta serbest oynama", "Gözlem": "—" if rec.get("rocking_at_tab_mm") is None else
             f"{pp._tr(rec['rocking_at_tab_mm'])} mm", "Model": f"{pp._tr(g['rocking_at_tab_total_mm'])} mm"}]
    acc, tp, warnings = pred["acceptance"], pred["test_plan"], []
    if rec["fold_reached_deg"] < acc["fold_min_deg"]:
        warnings.append(f"Katlanma {acc['fold_min_deg']:.0f}° eşiğinin altında.")
    if not rec["open_stop_seats"]:
        warnings.append("Açık stop oturmuyor.")
    if not rec["rotation_free"]:
        warnings.append("Dil elle serbest dönmüyor.")
    if not (rec["clip_installs"] and rec["clip_retains"]):
        warnings.append("Klips takılmadı veya yerinde kalmadı.")
    if rec["insertion_fit"] in fit.FITS[:2]:                 # no entry, or only with force
        warnings.append(f"Pim geçmesi: {rec['insertion_fit']}.")
    num = lambda k: rec.get(k) if isinstance(rec.get(k), (int, float)) else None      # noqa: E731
    if num("end_play_total_mm") is not None and num("end_play_total_mm") > acc["end_play_max_mm"]:
        warnings.append(f"Eksenel boşluk {pp._tr(acc['end_play_max_mm'])} mm eşiğinin üstünde.")
    for before, after, what in (("end_play_total_mm", "end_play_after_mm", "eksenel boşluk"),
                                ("rocking_at_tab_mm", "rocking_after_mm", "tırnaktaki oynama")):
        if num(before) is not None and num(after) is not None and num(after) - num(before) > acc["play_growth_max_mm"]:
            warnings.append(f"Çevrimlerden sonra {what} {pp._tr(acc['play_growth_max_mm'])} mm'den fazla arttı.")
    if num("tension_residual_mm") is not None and num("tension_residual_mm") > acc["tension_residual_max_mm"]:
        warnings.append(f"Çekmede kalıcı uzama {pp._tr(acc['tension_residual_max_mm'])} mm eşiğinin üstünde.")
    if num("tension_max_n") is not None and num("tension_residual_mm") is None:
        warnings.append("Çekme kuvveti bildirildi, kalıcı uzama bildirilmedi.")
    top = max(tp["tension_steps_n"] + tp["tension_steps_metal_pin_n"])
    if num("tension_max_n") is not None and num("tension_max_n") > top:
        warnings.append(f"Çekme kuvveti protokolün en büyük adımının ({top:g} N) üstünde.")
    if num("stop_max_n") is not None and num("stop_max_n") > max(tp["stop_steps_n"]):
        warnings.append(f"Stop kuvveti protokolün en büyük adımının ({max(tp['stop_steps_n']):g} N) üstünde.")
    declared = pred.get("declared_process") or {}
    for k in ("print_material_family", "print_nozzle_mm", "print_layer_mm", "print_walls", "print_infill_fraction"):
        if declared.get(k) is not None and rec.get(k) is not None and rec[k] != declared[k]:
            warnings.append(f"Baskı süreci beyan edilenden farklı: {k} = {rec[k]} (beyan: {declared[k]}).")
    if (rec.get("damage_observed") or "").strip():
        warnings.append("Hasar bildirildi: " + rec["damage_observed"].strip())
    return {"label": "çatal–dil numune gözlemi (tasarıma uygulanmaz)", "evidence": EVIDENCE, "direct_for_metal": False,
            "applied": False, "record_sha256": hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest(),
            "rows": rows, "warnings": warnings}


def build(d: PrototypeDesign, spec: clevis.ClevisSpec) -> dict:
    """The specimen, the printed pins and the clip, with the open assembly posed."""
    b3d = cad._b3d()
    sp = clevis.specimen(d, spec)
    T = spec.thickness_mm
    pins = {dia: pp.pin_solid(dia, T, k) for k, dia in enumerate(PIN_DIAMETERS_MM)}
    clip = pp.clip_solid()
    g0, g1, top = pp._groove_z(T)
    loc = sp["meta"]["location"]
    z_head = -0.5 * T - pp.SPEC.head_height_mm
    place = lambda shape, w: loc * (b3d.Pos(0.0, 0.0, w) * shape)        # noqa: E731
    posed = {"pin": place(pins[3.8], z_head), "clip": place(clip, z_head + g0)}
    return {"specimen": sp, "pins": pins, "clip": clip, "posed": posed, "pin_length_mm": top,
            "groove_mm": (g0, g1), "z_head_mm": z_head}


def kit_identity(d: PrototypeDesign, spec: clevis.ClevisSpec) -> str:
    """Identity of the printed kit: the joint (``clevis.identity``) and everything else that shapes the parts and the
    protocol a record answers to: the specimen's fixtures, the pin set and clip, the load steps and the thresholds."""
    key = {"kind": SCHEMA, "joint": clevis.identity(d, spec),
           "fixtures": [clevis.SPECIMEN_STUB_MM, clevis.CLAMP_MM, clevis.TAB_MM, clevis.TAB_HOLE_MM],
           "pins": PIN_DIAMETERS_MM, "pin_spec": asdict(pp.SPEC), "reference_rpm": REFERENCE_RPM,
           "steps": [TENSION_STEPS_N, TENSION_STEPS_METAL_PIN_N, STOP_STEPS_N, FLAP_STEPS_N], "judgement": JUDGEMENT}
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()


def step_checks(d: PrototypeDesign, spec: clevis.ClevisSpec, joint: dict, tab_lever_mm: float) -> list[dict]:
    """The model's own stresses at the largest step of each load test, with the design's safety factor: a step the
    model cannot carry is not offered (``predictions`` refuses it). Hand rows only; they do not bound a real part."""
    mat, sf = clevis.MATERIALS[d.print_model.material], d.operating.safety_factor
    lever = joint["meta"]["stop_lever_mm"]
    arm = spec.cheek_mm / 2.0 + spec.axial_gap_mm + spec.tongue_mm / 4.0
    dia = min(PIN_DIAMETERS_MM)                             # the thinnest printed pin
    out = []

    def add(step, key, label, stress, allow):
        out.append({"step": step, "key": key, "label": label, "stress_mpa": stress, "allowable_mpa": allow,
                    "utilisation_with_safety_factor": sf * stress / allow})

    def rows(step, force=0.0, couple=0.0, stop=0.0, keys=()):
        load = {"rpm": 0.0, "aero_included": True, "pin_force_inplane_n": force, "pin_couple_nmm": couple, "stop_force_n": stop}
        for r in clevis.strength(joint, load):
            if r["key"] in keys:
                add(step, r["key"], r["label"], r["stress_mpa"], r["allowable_mpa"])
    F = TENSION_STEPS_N[-1]
    # the printed pin stands upright on the plate: its bending and its shear planes load the layer bonds
    add(f"çekme {F:g} N, basılı pim Ø{dia:g}", "printed_pin_bending", "Basılı pim eğilmesi (katmanlar arası)",
        32.0 * (F / 2.0) * arm / (math.pi * dia ** 3), mat["tensile_z_mpa"])
    add(f"çekme {F:g} N, basılı pim Ø{dia:g}", "printed_pin_shear", "Basılı pim çift kesme (katmanlar arası)",
        (F / 2.0) / (math.pi * dia * dia / 4.0), mat["tensile_z_mpa"])
    F = TENSION_STEPS_METAL_PIN_N[-1]
    rows(f"çekme {F:g} N, metal pim", force=F, keys=("bearing_tongue", "bearing_cheeks", "net_tongue", "shear_out_tongue",
                                                    "neck_tongue", "net_cheeks", "cheek_root"))
    Fs = STOP_STEPS_N[-1] * tab_lever_mm / lever
    rows(f"stop {STOP_STEPS_N[-1]:g} N", stop=Fs, keys=("stop_face", "stop_tail_bending", "stop_tail_root"))
    rows(f"pim eksenine paralel {FLAP_STEPS_N[-1]:g} N", couple=FLAP_STEPS_N[-1] * tab_lever_mm, keys=("cheek_root", "bearing_cheeks"))
    return out


def predictions(d: PrototypeDesign, spec: clevis.ClevisSpec, kit: dict, sweep: dict, joint: dict, contact_solution=None) -> dict:
    """``joint``: the full-blade joint (``clevis.build``). The reference case is the full outer blade's load: the
    specimen's short stub is never spun and its own mass is not the load the joint is sized for.
    ``contact_solution``: an optional FE summary of this joint ({force_n, tab_displacement_mm, source})."""
    sp = kit["specimen"]
    fr, pl = sp["meta"]["frame"], clevis.play(spec)
    ld = clevis.loads(joint, REFERENCE_RPM)
    lever = sp["meta"]["tab_lever_mm"]
    rows = clevis.strength(joint, ld)
    checks = step_checks(d, spec, joint, lever)
    over = [c for c in checks if not c["utilisation_with_safety_factor"] <= 1.0]
    if over:
        raise ValueError("Yük adımı modelin taşıyabildiğinin üstünde: " + "; ".join(f"{c['step']}: {c['label']}" for c in over))
    if not TENSION_STEPS_METAL_PIN_N[-1] < ld["cf_force_n"]:
        raise ValueError("En büyük çekme adımı referans merkezkaç kuvvetinin altında değil.")
    acc = {"fold_min_deg": math.floor(sweep["clear_to_deg"] - JUDGEMENT["fold_margin_deg"]),
           "end_play_max_mm": pl["axial_float_mm"] + JUDGEMENT["end_play_margin_mm"],
           "play_growth_max_mm": JUDGEMENT["play_growth_max_mm"], "tension_residual_max_mm": JUDGEMENT["tension_residual_max_mm"],
           "basis": "katlanma ve eksenel boşluk eşiği modelden (katı tarama, yuva boşluğu) ve seçilmiş bir paydan; "
                    "boşluk artışı ve kalıcı uzama eşikleri seçilmiş değerlerdir (kumpas çözünürlüğünün birkaç katı)"}
    return {
        "schema": clevis.KIT_SCHEMA, "kit_design_sha256": kit_identity(d, spec), "joint_sha256": clevis.identity(d, spec),
        "kit_design_name": f"{d.name}-{spec.name}",
        "design_sha256": d.identity, "evidence": EVIDENCE, "physical_qualification": False, "operating_envelope": None,
        "rpm_limit": None, "pin_diameters_mm": list(PIN_DIAMETERS_MM), "coupon_steps_mm": [], "spec": asdict(spec),
        "geometry": {"knuckle_thickness_mm": spec.thickness_mm, "tongue_mm": spec.tongue_mm, "cheek_mm": spec.cheek_mm,
                     "slot_width_mm": spec.tongue_mm + 2.0 * spec.axial_gap_mm, "end_play_total_mm": pl["axial_float_mm"],
                     "rocking_deg": pl["rocking_deg"], "rocking_at_tab_total_mm": 2.0 * lever * math.tan(math.radians(pl["rocking_deg"])),
                     "hole_diameter_mm": spec.hole_diameter_mm, "lap_radius_mm": spec.lap_radius_mm,
                     "wall_radius_mm": spec.wall_radius_mm, "pin_length_mm": kit["pin_length_mm"],
                     "pin_under_head_to_groove_mm": kit["groove_mm"][0] - pp.SPEC.head_height_mm,
                     "tab_lever_mm": lever, "clamp_hole_to_pin_mm": sp["meta"]["clamp_hole_to_pin_mm"],
                     "axis_tilt_deg": fr["tilt_deg"], "pin_to_leading_edge_mm": fr["to_le_mm"],
                     "pin_to_trailing_edge_mm": fr["to_te_mm"], "blade_thickness_at_pin_mm": fr["blade_thickness_at_pin_mm"],
                     "stop_lever_mm": sp["meta"]["stop_lever_mm"], "stop_face_mm2": sp["meta"]["stop_face_mm2"],
                     "tab_radius_mm": spec.tab_radius_mm, "tongue_neck_mm2": joint["meta"]["tongue_neck_mm2"]},
        "fold": {"direction": "ileri (uç hücum kenarına doğru)" if spec.fold > 0 else "geri (uç firar kenarına doğru)",
                 "law_travel_deg": sweep["law_travel_deg"], "clear_to_deg": sweep["clear_to_deg"],
                 "first_contact_deg": sweep["first_contact_deg"], "step_deg": sweep["step_deg"],
                 "open_overlap_mm3": sweep["open_overlap_mm3"], "stop_engages": sweep["stop_engages"],
                 "failed_poses_deg": sweep["failed_poses_deg"],
                 "method": "katı modelde örtüşme hacmi ve yüzey mesafesi; çözülemeyen poz temas sayılır; ilk temas 0,25°'ye inceltildi"},
        "reference_case": {"rpm": REFERENCE_RPM, "note": "referans durum; izin verilen devir değildir",
                           "outer_blade_mass_g": ld["outer_mass_g"], "cf_force_n": ld["cf_force_n"],
                           "seating_moment_nmm": ld["seating_moment_nmm"], "seated": ld["seated"],
                           "stop_force_n": ld["stop_force_n"], "pin_force_n": ld["pin_force_inplane_n"],
                           "screening": {r["key"]: {"stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"]} for r in rows}},
        "test_plan": {"tension_steps_n": list(TENSION_STEPS_N), "tension_steps_metal_pin_n": list(TENSION_STEPS_METAL_PIN_N),
                      "stop_steps_n": list(STOP_STEPS_N), "flap_steps_n": list(FLAP_STEPS_N),
                      "stop_moment_at_max_nmm": STOP_STEPS_N[-1] * lever, "flap_moment_at_max_nmm": FLAP_STEPS_N[-1] * lever,
                      "largest_tension_over_reference": TENSION_STEPS_METAL_PIN_N[-1] / ld["cf_force_n"],
                      "safety_factor": d.operating.safety_factor, "checks": checks,
                      "basis": "adımlar seçilmiş sabit değerlerdir; model her adımın en büyüğünü emniyet katsayısıyla denetler"},
        "contact_solution": contact_solution,
        "acceptance": acc, "declared_process": fit.declared_prefill(d),
    }


COLORS = {"catal": "#4c78a8", "dil": "#e45756", "pim": "#3a3a3a", "klips": "#54a24b"}


def _color(name):
    return next((c for k, c in COLORS.items() if k in name), "#888888")


def _figures(d, spec, kit, sweep, folder: Path) -> list:
    """Assembly views of the specimen (CAD previews, not slicer previews)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    b3d = cad._b3d()
    sp = kit["specimen"]
    fr = sp["meta"]["frame"]
    back = sp["meta"]["location"].inverse()                      # blade frame → hinge frame
    loc_parts = {"catal": back * sp["inner"], "dil": back * sp["outer"], "pim": back * kit["posed"]["pin"],
                 "klips": back * kit["posed"]["clip"]}
    files = []

    def mesh(shape):
        v, f = cad.tessellate(shape, 0.05, 0.3)
        return v, f

    # 1) assembled, open: from above and from below (hinge frame)
    fig = plt.figure(figsize=(15, 7.2))
    meshes = [(*mesh(s), _color(k)) for k, s in loc_parts.items()]
    for k, (elev, azim, sub) in enumerate(((28, -60, "üstten: klips ve pim ucu"), (-28, -60, "alttan: pim kafası"))):
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        lo, hi = pp._scene(ax, meshes)
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(hi - lo)
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel("u, veter [mm]"); ax.set_ylabel("v, açıklık [mm]"); ax.set_zlabel("w, pim ekseni [mm]")
        ax.set_title(sub, fontsize=10)
    fig.suptitle(f"{d.name}-{spec.name} çatal–dil numunesi — montajlı, açık konum (θ = 0°), pim Ø3,80\n"
                 "CAD önizleme (montaj katıları) — dilimleyici önizlemesi değil", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / "montaj_acik.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)

    # 2) exploded along the pin axis
    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    off = {"catal": 0.0, "dil": 14.0, "pim": -16.0, "klips": 26.0}
    meshes = []
    for k, s in loc_parts.items():
        v, f = mesh(s)
        meshes.append((v + np.array([0.0, 28.0 if k == "dil" else 0.0, off[k] if k != "dil" else 0.0]), f, _color(k)))
    lo, hi = pp._scene(ax, meshes)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo)
    ax.view_init(elev=24, azim=-58)
    ax.set_xlabel("u [mm]"); ax.set_ylabel("v [mm]"); ax.set_zlabel("w [mm]")
    ax.set_title("Patlatılmış montaj: çatal (mavi), dil (kırmızı, açıklık boyunca çekilmiş),\npim alttan (koyu), klips üstten (yeşil)",
                 fontsize=10)
    fig.tight_layout()
    p = folder / "gorseller" / "patlatilmis_montaj.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)

    # 3) section through the pin axis along the span, and plan views at three fold angles
    fig, axes = plt.subplots(1, 4, figsize=(19, 5.2), gridspec_kw={"width_ratios": [1.5, 1, 1, 1]})
    slab = cad._box(b3d, -0.1, 0.1, -clevis.BIG, clevis.BIG, -clevis.BIG, clevis.BIG)
    ax = axes[0]
    for k in ("catal", "dil", "pim", "klips"):
        cut = clevis._bool("&", loc_parts[k], slab)
        polys = []
        for s in b3d.Compound(cut).solids():
            v, f = mesh(s)
            polys += [v[list(t)][:, [1, 2]] for t in f]
        ax.add_collection(PolyCollection(polys, facecolors=_color(k), edgecolors="none"))
    T, tt = spec.thickness_mm, spec.tongue_mm
    ax.set_xlim(-(spec.wall_radius_mm + spec.root_length_mm + 6), spec.wall_radius_mm + 8)
    ax.set_ylim(-0.5 * T - 4.0, 0.5 * T + 6.5)
    ax.set_aspect("equal")
    ax.axvline(0.0, color="k", ls="-.", lw=0.7)
    ax.set_xlabel("v, pim ekseninden açıklık boyunca [mm] (+ dışa)"); ax.set_ylabel("w, pim ekseni [mm]")
    ax.set_title(f"Pim ekseninden kesit: dil {pp._tr(tt, 1)} mm, yuva {pp._tr(tt + 2 * spec.axial_gap_mm)} mm,\n"
                 f"yanaklar 2 × {pp._tr(spec.cheek_mm, 1)} mm, toplam {pp._tr(T, 1)} mm; delik Ø{pp._tr(spec.hole_diameter_mm)}", fontsize=9)
    ax.grid(alpha=0.3)
    limit = sweep["clear_to_deg"]
    inner_v, inner_f = mesh(loc_parts["catal"])
    for ax, ang in zip(axes[1:], (0.0, 0.5 * limit, limit)):
        o = loc_parts["dil"].rotate(b3d.Axis.Z, spec.fold * ang)
        v, f = mesh(o)
        ax.add_collection(PolyCollection([inner_v[list(t)][:, :2] for t in inner_f], facecolors=_color("catal"), edgecolors="none", alpha=0.9))
        ax.add_collection(PolyCollection([v[list(t)][:, :2] for t in f], facecolors=_color("dil"), edgecolors="none", alpha=0.6))
        ax.plot(0, 0, "k+", ms=8)
        ax.set_xlim(-62, 34); ax.set_ylim(-66, 60)
        ax.set_aspect("equal")
        ax.set_xlabel("u, veter [mm] (hücum kenarı −u)"); ax.set_ylabel("v, açıklık [mm]")
        ax.set_title(f"θ = {spec.fold * ang:+.0f}°" + (" (açık, stop)" if ang == 0 else " (serbest sınır)" if ang == limit else ""), fontsize=9)
        ax.grid(alpha=0.3)
    fig.suptitle("Kesit ve katlanma konumları (menteşe düzleminde üstten) — CAD önizleme", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / "kesit_ve_katlanma.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)
    return files


def _plate_preview(folder: Path, stem: str, title: str) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    objs = pp.read_3mf(folder / "3mf" / f"{stem}.3mf")
    fig = plt.figure(figsize=(15, 6.5))
    ax = fig.add_subplot(1, 2, 1)
    zmax = 0.0
    for name, V, F in objs:
        ax.add_collection(PolyCollection([V[list(t)][:, :2] for t in F], facecolors=_color(name), edgecolors="none", alpha=0.9))
        ax.text(V[:, 0].min(), V[:, 1].max() + 1.0, name, fontsize=7)
        zmax = max(zmax, float(V[:, 2].max()))
    allv = np.vstack([V for _, V, _ in objs])
    ax.set_xlim(allv[:, 0].min() - 5, allv[:, 0].max() + 5); ax.set_ylim(allv[:, 1].min() - 5, allv[:, 1].max() + 8)
    ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_xlabel("tabla X [mm]"); ax.set_ylabel("tabla Y [mm]")
    ax.set_title(f"Üstten (z = 0 tabla düzlemi); en yüksek nesne {zmax:.1f} mm", fontsize=10)
    ax3 = fig.add_subplot(1, 2, 2, projection="3d")
    lo, hi = pp._scene(ax3, [(V, F, _color(name)) for name, V, F in objs])
    ax3.set_xlim(lo[0], hi[0]); ax3.set_ylim(lo[1], hi[1]); ax3.set_zlim(0, hi[2])
    ax3.set_box_aspect(hi - np.array([lo[0], lo[1], 0.0]))
    ax3.view_init(elev=28, azim=-60)
    ax3.set_xlabel("X"); ax3.set_ylabel("Y")
    fig.suptitle(f"{title}\nCAD önizleme: `3mf/{stem}.3mf` dosyasından okundu — dilimleyici önizlemesi DEĞİL "
                 "(destek, brim ve takım yolları gösterilmez)", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / f"onizleme_{stem}.png"
    fig.savefig(p, dpi=110); plt.close(fig)
    return p


def export_package(d: PrototypeDesign, spec: clevis.ClevisSpec, folder: Path, sweep: dict | None = None,
                   contact_solution: dict | None = None) -> dict:
    """Self-contained Turkish operator package of the short test joint: two plates (3MF, print orientation), STL per
    part, STEP per part (assembly frame, open), views, guides, the test protocol, the form and the record template.
    ``sweep``: the fold sweep of this specimen (computed when not given). A specimen whose model is not clean (an
    overlap or an unresolved pose when open, a stop that does not engage, an unresolved pose in the fold) is not
    packaged."""
    if spec.fold != 1:
        raise ValueError("Paket belgeleri ileri katlanan mafsal için yazılmıştır (fold = +1).")
    b3d = cad._b3d()
    folder = Path(folder)
    kit = build(d, spec)
    sp = kit["specimen"]
    sweep = clevis.sweep(sp, step_deg=2.0) if sweep is None else sweep
    if sweep["open_overlap_mm3"] is None or sweep["open_overlap_mm3"] > clevis.OVERLAP_MM3 or not sweep["stop_engages"] \
            or sweep["failed_poses_deg"] or sweep["first_contact_deg"] is None:
        raise ValueError(f"Numune modeli temiz değil, paket yazılmadı: açık konum örtüşmesi {sweep['open_overlap_mm3']}, stop "
                         f"{sweep['stop_engages']}, çözülemeyen pozlar {sweep['failed_poses_deg']}, ilk temas {sweep['first_contact_deg']}.")
    for sub in ("3mf", "stl", "step", "gorseller"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    tag = spec.name
    inner, outer = clevis.print_oriented(sp)
    small = []
    for i, (dia, pin) in enumerate(kit["pins"].items()):
        small.append((f"{tag}_pim_D{dia:.2f}_{i}centik", pin.translate(b3d.Vector(8.0 + 14.0 * i, 8.0, 0.0))))
    for i in range(2):
        small.append((f"{tag}_klips_{i + 1}", kit["clip"].translate(b3d.Vector(10.0 + 16.0 * i, 24.0, 0.0))))
    dims_a, files = pp._write_plate(folder, "01A_kucuk_parcalar", small)
    outer = outer.translate(b3d.Vector(0.0, inner.bounding_box().size.Y + 10.0, 0.0))
    dims_b, files_b = pp._write_plate(folder, "01B_catal_ve_dil", [(f"{tag}_catal", inner), (f"{tag}_dil", outer)])
    files += files_b
    assembly = {f"{tag}_catal": sp["inner"], f"{tag}_dil": sp["outer"], f"{tag}_klips": kit["posed"]["clip"],
                f"{tag}_pim_D3.80": kit["posed"]["pin"]}
    for name, shape in assembly.items():
        b3d.export_step(shape, str(folder / "step" / f"{name}.step"))
        files.append(folder / "step" / f"{name}.step")
    files += _figures(d, spec, kit, sweep, folder)
    files += [_plate_preview(folder, "01A_kucuk_parcalar", "Plaka 01A — pimler ve klipsler (destek yok, brim yok)"),
              _plate_preview(folder, "01B_catal_ve_dil", "Plaka 01B — çatal (kenarı üzerinde) ve dil (düz); destek yok, 3 mm brim")]
    pred = pp._jsonable(predictions(d, spec, kit, sweep, clevis.build(d, spec), contact_solution))
    from . import clevis_docs
    docs = {"00_ONCE_BENI_OKU.md": clevis_docs.start(d, spec, pred), "BASKI_REHBERI.md": clevis_docs.guide(d, spec, pred, dims_a, dims_b),
            "MONTAJ.md": clevis_docs.assembly(d, spec, pred), "DENEME_PROTOKOLU.md": clevis_docs.protocol(d, spec, pred),
            "BASKI_VE_DENEME_KAYDI.md": clevis_docs.form(d, spec, pred),
            "deneme_kaydi.json": template(pred, fit.declared_prefill(d)),
            "predictions.json": json.dumps(pred, indent=1, ensure_ascii=False),
            "spec.json": json.dumps({"reference_design": json.loads(to_json(d)), "clevis": asdict(spec)}, indent=1,
                                    ensure_ascii=False)}
    for name, text in docs.items():
        (folder / name).write_text(text, encoding="utf-8")
        files.append(folder / name)
    sums = [(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(folder).as_posix()) for p in sorted(files)]
    (folder / "SHA256SUMS").write_text("".join(f"{h}  {n}\n" for h, n in sums), encoding="utf-8")
    return {"predictions": pred, "files": sums, "dims": dims_a + dims_b, "sweep": sweep}
