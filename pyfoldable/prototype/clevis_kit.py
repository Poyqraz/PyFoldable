"""Operator package and trial record of the clevis/tongue short test joint (``clevis.specimen``).

A hand-assembled, hand-loaded specimen with a temporary printed pin. Its observations are **clevis-kit
observations**: they belong to this kit's identity, they are never applied to a design, and they are not evidence
for a metal pin, for a full blade or for any operating speed. Physical qualification: false.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from . import cad, clevis, fit, printed_pin as pp
from .design import PrototypeDesign, to_json

SCHEMA_V1 = "pyfoldable.prototype.clevis_trial/1"    # the CT1 kit (archived): one free-text pin for every load test
SCHEMA = "pyfoldable.prototype.clevis_trial/2"       # each load trial names its own pin
EVIDENCE = "clevis_kit_observation"
PIN_DIAMETERS_MM = (3.7, 3.8, 3.9)                    # the CT1 kit's printed pins (Ø4 joint)


def printed_pins(spec: clevis.ClevisSpec) -> tuple:
    """Printed pin diameters of a joint: 0.3, 0.2 and 0.1 mm under the metal pin (0, 1, 2 notches on the head rim).
    For a Ø4 joint these are the 3.70 / 3.80 / 3.90 mm of the F1S and CT1 kits."""
    return tuple(round(spec.pin_diameter_mm - x, 2) for x in (0.3, 0.2, 0.1))


def pin_hardware(spec: clevis.ClevisSpec) -> pp.PinSpec:
    """Head, groove and clip of the printed pin. Up to Ø4 it is the F1S pin; a Ø5 pin gets a head, a groove root and
    a clip one millimetre larger, so the groove is no deeper than on the Ø4 pin."""
    if spec.pin_diameter_mm <= 4.0 + 1e-9:
        return pp.SPEC
    grow = spec.pin_diameter_mm - 4.0
    return replace(pp.SPEC, head_diameter_mm=pp.SPEC.head_diameter_mm + grow, groove_root_mm=pp.SPEC.groove_root_mm + grow,
                   clip_seat_mm=pp.SPEC.clip_seat_mm + grow, clip_mouth_mm=pp.SPEC.clip_mouth_mm + grow,
                   clip_lead_mm=pp.SPEC.clip_lead_mm + grow)
REFERENCE_RPM = 6000.0                                # reference case for the predictions, not a permitted speed
TENSION_STEPS_N = (20.0, 40.0)                        # with a printed pin (upright PLA: the pin is the weak part)
TENSION_STEPS_METAL_PIN_N = (60.0, 80.0)              # only with a metal Ø4 pin
STOP_STEPS_N = (1.0, 2.0, 4.0, 6.0)                   # at the load tab, toward the stop
FLAP_STEPS_N = (0.5, 1.0, 2.0)                        # at the load tab, along the pin axis (plates: the CT1 kit as issued)
# a blended cheek is a thinner skin: CT4's contact solution gives 11 MPa at a sharp edge at 1 N and has no converged
# solution at 2 N, so the largest step is 1 N; 0.25 N is added below the contact onset so that the knee is bracketed
FLAP_STEPS_BLENDED_N = (0.25, 0.5, 1.0)


def flap_steps(spec: clevis.ClevisSpec) -> tuple:
    return FLAP_STEPS_BLENDED_N if spec.skin == "blended" else FLAP_STEPS_N
# chosen values, not model results: margins and thresholds of the acceptance table
JUDGEMENT = {"fold_margin_deg": 5.0, "end_play_margin_mm": 0.4, "play_growth_max_mm": 0.2, "tension_residual_max_mm": 0.1}

_P = fit.FIELDS
FIELDS_V1 = {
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


# /2: the load tests are a list of trials, each with the pin it was run with. The four summary fields of /1 (one
# free-text pin, one largest pull, one largest stop force, one flap note) could not say which pin carried which load.
TESTS = ("çekme", "stop", "pim ekseni")              # span-wise pull, toward the stop, along the pin axis (at the tab)
PIN_TYPES = ("basılı", "metal")
PARTS = ("pim", "dil", "çatal", "klips")
MAX_TRIALS = 40
PIN_MEASURED_TOL_MM = 0.15                           # a measured pin this far from its nominal diameter is another pin
TRIAL_FIELDS = {                                      # key -> (kind, range, required)
    "test": ("test", None, True), "pin_type": ("pin_type", None, False),
    "pin_nominal_mm": ("num", (1.0, 10.0), False), "pin_measured_mm": ("num", (1.0, 10.0), False),
    "force_n": ("num", (0.0, 500.0), True), "lever_mm": ("num", (1.0, 500.0), False), "repeats": ("int", (1, 1000), False),
    "residual_mm": ("num", (0.0, 5.0), False), "deflection_mm": ("num", (0.0, 50.0), False),
    "stop_held": ("bool", None, False), "damaged_part": ("part", None, False), "damage": ("text", None, False),
    "note": ("text", None, False)}
FIELDS = {**{k: v for k, v in FIELDS_V1.items() if k not in ("load_test_pin", "tension_max_n", "tension_residual_mm",
                                                           "stop_max_n", "flap_deflection_note")},
          "load_trials": ("trials", None, False, "yük denemeleri: her biri {test: " + " / ".join(TESTS) + ", pin_type: "
                          + " / ".join(PIN_TYPES) + ", pin_nominal_mm, pin_measured_mm, force_n, lever_mm, repeats, "
                          "residual_mm (çekme), deflection_mm (pim ekseni), stop_held (stop), damaged_part: "
                          + " / ".join(PARTS) + ", damage, note}")}


def _schema(pred: dict) -> str:
    """The record schema of a kit: the one its package declares; the archived CT1 kit predates the declaration."""
    schema = pred.get("record_schema", SCHEMA_V1)
    if schema not in (SCHEMA_V1, SCHEMA):
        raise ValueError(f"paketin kayıt şeması tanınmıyor: {schema!r}")
    return schema


def template(pred: dict, prefill: dict | None = None) -> str:
    fields = FIELDS_V1 if _schema(pred) == SCHEMA_V1 else FIELDS
    rec = {k: None for k in fields}
    rec.update(schema=_schema(pred), kit_design_sha256=pred["kit_design_sha256"], notes="")
    if "load_trials" in fields:
        rec["load_trials"] = []
    rec.update({k: v for k, v in (prefill or {}).items() if k in fields and v is not None})
    return json.dumps(rec, indent=1, ensure_ascii=False)


def _trials(raw) -> list:
    """Validated load trials (a pasted list is a trust boundary: every key, type and range is checked)."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_TRIALS:
        raise fit.RecordError(f"load_trials: en çok {MAX_TRIALS} denemeli bir liste olmalı")
    errs, out = [], []
    for k, tr in enumerate(raw, start=1):
        if not isinstance(tr, dict):
            errs.append(f"load_trials[{k}]: nesne olmalı")
            continue
        errs += [f"load_trials[{k}]: bilinmeyen alan {key}" for key in tr if key not in TRIAL_FIELDS]
        for key, (kind, rng, required) in TRIAL_FIELDS.items():
            v = tr.get(key)
            if v is None:
                if required:
                    errs.append(f"load_trials[{k}].{key}: zorunlu")
                continue
            ok = {"test": v in TESTS, "pin_type": v in PIN_TYPES, "part": v in PARTS, "bool": isinstance(v, bool),
                  "text": isinstance(v, str) and len(v) <= 500,
                  "num": fit._number(v) and rng is not None and rng[0] <= v <= rng[1],
                  "int": isinstance(v, int) and not isinstance(v, bool) and rng is not None and rng[0] <= v <= rng[1]}[kind]
            if not ok:
                errs.append(f"load_trials[{k}].{key}: geçersiz değer")
        out.append({key: tr.get(key) for key in TRIAL_FIELDS})
    if errs:
        raise fit.RecordError("; ".join(errs))
    return out


def parse(text: str, pred: dict) -> dict:
    """Validated record for this kit, in the schema its package declares. A record of another kit or of the other
    schema is refused."""
    if _schema(pred) == SCHEMA_V1:
        return fit.parse(text, pred, fields=FIELDS_V1, schema=SCHEMA_V1)
    rec = fit.parse(text, pred, fields=FIELDS, schema=SCHEMA)
    rec["load_trials"] = _trials(rec.get("load_trials"))
    return rec


def _load_flags_v1(rec: dict, tp: dict, acc: dict) -> tuple[list, list]:
    """Warnings for the summary load fields of schema /1. Its pin is free text, so above the printed-pin step the
    hardware cannot be confirmed: such a record is flagged whatever the text says, and kept."""
    num = lambda k: rec.get(k) if isinstance(rec.get(k), (int, float)) else None      # noqa: E731
    warnings, printed, top = [], max(tp["tension_steps_n"]), max(tp["tension_steps_n"] + tp["tension_steps_metal_pin_n"])
    pull = num("tension_max_n")
    if num("tension_residual_mm") is not None and num("tension_residual_mm") > acc["tension_residual_max_mm"]:
        warnings.append(f"Çekmede kalıcı uzama {pp._tr(acc['tension_residual_max_mm'])} mm eşiğinin üstünde.")
    if pull is not None and num("tension_residual_mm") is None:
        warnings.append("Çekme kuvveti bildirildi, kalıcı uzama bildirilmedi.")
    if pull is not None and pull > top:
        warnings.append(f"Çekme kuvveti protokolün en büyük adımının ({top:g} N) üstünde.")
    elif pull is not None and pull > printed:
        said = (rec.get("load_test_pin") or "").strip() or "bildirilmedi"
        warnings.append(f"Çekme {pull:g} N, basılı pim sınırının ({printed:g} N) üstünde ve bu kayıt şemasında pim türü "
                        f"doğrulanamıyor (yazılan: {said}). Basılı pimle yapıldıysa protokol aşılmıştır; metal pimle "
                        "yapıldıysa bu kayıt bunu kanıtlamaz.")
    if num("stop_max_n") is not None and num("stop_max_n") > max(tp["stop_steps_n"]):
        warnings.append(f"Stop kuvveti protokolün en büyük adımının ({max(tp['stop_steps_n']):g} N) üstünde.")
    return warnings, []


def _load_flags(rec: dict, pred: dict) -> tuple[list, list]:
    """Per-trial judgement of schema /2: each trial against the protocol step of its own pin. An over-limit or
    unknown-hardware trial stays in the table with its flag; nothing is dropped or relabelled."""
    tp, acc = pred["test_plan"], pred["acceptance"]
    limits = {"çekme": {"basılı": max(tp["tension_steps_n"]), "metal": max(tp["tension_steps_metal_pin_n"])},
              "stop": {k: max(tp["stop_steps_n"]) for k in PIN_TYPES}, "pim ekseni": {k: max(tp["flap_steps_n"]) for k in PIN_TYPES}}
    metal_mm = pred["spec"]["pin_diameter_mm"]
    warnings, rows = [], []
    for k, tr in enumerate(rec.get("load_trials") or [], start=1):
        pin, test, force, state = tr["pin_type"], tr["test"], tr["force_n"], []
        limit = limits[test][pin or "basılı"]                 # unknown hardware is held to the printed-pin step
        what = f"Deneme {k} ({test}, {pin or 'pim türü bilinmiyor'}"
        what += "" if tr["pin_nominal_mm"] is None else f" Ø{pp._tr(tr['pin_nominal_mm'])}"
        what += ")"
        if pin is None:
            state.append("pim türü bilinmiyor")
            warnings.append(f"{what}: pim türü bildirilmedi; bilinmeyen donanım basılı pim sınırıyla değerlendirildi.")
        if force > limit + 1e-9:
            state.append(f"sınır {limit:g} N aşıldı")
            warnings.append(f"{what}: {force:g} N, bu pim için protokol sınırının ({limit:g} N) üstünde. Gözlem kayıtta "
                            + ("çekme denemesi olarak " if test == "çekme" else "") + "kalır; onay değildir.")
        if pin == "basılı" and tr["pin_nominal_mm"] is not None and not any(abs(tr["pin_nominal_mm"] - c) < 1e-9 for c in pred["pin_diameters_mm"]):
            state.append("pim çapı paketten değil")
            warnings.append(f"{what}: basılı pim çapı paketteki pimlerden biri değil.")
        if pin == "metal" and tr["pin_nominal_mm"] is not None and abs(tr["pin_nominal_mm"] - metal_mm) > 0.05:
            state.append("pim çapı modelden farklı")
            warnings.append(f"{what}: metal pim çapı modelin Ø{pp._tr(metal_mm)} piminden farklı.")
        if tr["pin_nominal_mm"] is not None and tr["pin_measured_mm"] is not None and abs(tr["pin_measured_mm"] - tr["pin_nominal_mm"]) > PIN_MEASURED_TOL_MM:
            state.append("ölçülen pim çapı nominalden farklı")
            warnings.append(f"{what}: ölçülen pim çapı ({pp._tr(tr['pin_measured_mm'])} mm) nominalden {pp._tr(PIN_MEASURED_TOL_MM)} mm'den fazla farklı.")
        if test == "çekme" and tr["residual_mm"] is None:
            state.append("kalıcı uzama bildirilmedi")
            warnings.append(f"{what}: çekme kuvveti bildirildi, kalıcı uzama bildirilmedi.")
        if tr["residual_mm"] is not None and tr["residual_mm"] > acc["tension_residual_max_mm"]:
            state.append("kalıcı uzama eşiği aşıldı")
            warnings.append(f"{what}: kalıcı uzama {pp._tr(acc['tension_residual_max_mm'])} mm eşiğinin üstünde.")
        if test == "stop" and tr["stop_held"] is None:
            state.append("stop sonucu bildirilmedi")
            warnings.append(f"{what}: stopun yük altında tutup tutmadığı bildirilmedi.")
        if tr["stop_held"] is False:
            state.append("stop tutmadı")
            warnings.append(f"{what}: stop yük altında tutmadı.")
        if tr["damaged_part"] or (tr["damage"] or "").strip():
            part = tr["damaged_part"] or "parça bildirilmedi"
            state.append(f"hasar ({part})")
            warnings.append(f"{what}: hasar ({part}): {(tr['damage'] or '').strip() or 'açıklama yok'}."
                            + (" Bu, mafsal gövdesinin değil pimin sonucudur." if tr["damaged_part"] == "pim" else ""))
        rows.append({"Deneme": k, "Tür": test, "Pim": pin or "bilinmiyor",
                     "Pim Ø (nominal / ölçülen) [mm]": " / ".join("—" if v is None else pp._tr(v) for v in
                                                                 (tr["pin_nominal_mm"], tr["pin_measured_mm"])),
                     "Kuvvet [N]": f"{force:g}", "Kol [mm]": pp._tr(tr["lever_mm"], 1) if tr["lever_mm"] is not None else
                     pp._tr(pred["geometry"]["tab_lever_mm"], 1) + " (yazılmadı: tırnak)",
                     "Tekrar": tr["repeats"] if tr["repeats"] is not None else "yazılmadı",
                     "Durum": "; ".join(state) or "uyarı yok"})
    return warnings, rows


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
    load_warnings, trials = _load_flags_v1(rec, tp, acc) if _schema(pred) == SCHEMA_V1 else _load_flags(rec, pred)
    warnings += load_warnings
    declared = pred.get("declared_process") or {}
    for k in ("print_material_family", "print_nozzle_mm", "print_layer_mm", "print_walls", "print_infill_fraction"):
        if declared.get(k) is not None and rec.get(k) is not None and rec[k] != declared[k]:
            warnings.append(f"Baskı süreci beyan edilenden farklı: {k} = {rec[k]} (beyan: {declared[k]}).")
    if (rec.get("damage_observed") or "").strip():
        warnings.append("Hasar bildirildi: " + rec["damage_observed"].strip())
    return {"label": "çatal–dil numune gözlemi (tasarıma uygulanmaz)", "evidence": EVIDENCE, "direct_for_metal": False,
            "applied": False, "record_sha256": hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest(),
            "rows": rows, "trials": trials, "warnings": warnings}


def build(d: PrototypeDesign, spec: clevis.ClevisSpec) -> dict:
    """The specimen, the printed pins and the clip, with the open assembly posed."""
    b3d = cad._b3d()
    sp = clevis.specimen(d, spec)
    T = spec.thickness_mm
    hw = pin_hardware(spec)
    pins = {dia: pp.pin_solid(dia, T, k, hw) for k, dia in enumerate(printed_pins(spec))}
    clip = pp.clip_solid(hw)
    g0, g1, top = pp._groove_z(T, hw)
    loc = sp["meta"]["location"]
    z_head = -0.5 * T - hw.head_height_mm
    place = lambda shape, w: loc * (b3d.Pos(0.0, 0.0, w) * shape)        # noqa: E731
    posed = {"pin": place(pins[printed_pins(spec)[1]], z_head), "clip": place(clip, z_head + g0)}
    return {"specimen": sp, "pins": pins, "clip": clip, "posed": posed, "pin_length_mm": top,
            "groove_mm": (g0, g1), "z_head_mm": z_head}


def hardware_posed(joint: dict) -> dict:
    """The middle printed pin and the clip in place on a joint in the open pose (specimen or full blade): the head
    under one cheek, the clip in its groove beyond the other."""
    b3d = cad._b3d()
    spec = joint["spec"]
    hw, T, loc = pin_hardware(spec), spec.thickness_mm, joint["meta"]["location"]
    z_head = -0.5 * T - hw.head_height_mm
    place = lambda shape, w: loc * (b3d.Pos(0.0, 0.0, w) * shape)        # noqa: E731
    return {"pin": place(pp.pin_solid(printed_pins(spec)[1], T, 1, hw), z_head),
            "clip": place(pp.clip_solid(hw), z_head + pp._groove_z(T, hw)[0])}


def kit_identity(d: PrototypeDesign, spec: clevis.ClevisSpec) -> str:
    """Identity of the printed kit: the joint (``clevis.identity``) and everything else that shapes the parts and the
    protocol a record answers to: the specimen's fixtures, the pin set and clip, the load steps and the thresholds."""
    key = {"kind": SCHEMA, "joint": clevis.identity(d, spec),
           "fixtures": [clevis.SPECIMEN_STUB_MM, clevis.CLAMP_MM, clevis.TAB_MM, clevis.TAB_HOLE_MM],
           "layout": "both parts on the edge flat",
           "pins": printed_pins(spec), "pin_spec": asdict(pin_hardware(spec)), "reference_rpm": REFERENCE_RPM,
           "steps": [TENSION_STEPS_N, TENSION_STEPS_METAL_PIN_N, STOP_STEPS_N, flap_steps(spec)], "judgement": JUDGEMENT}
    if spec.skin == "plates":                                # the form the CT1 kit was issued in: its hash must not change
        key["kind"] = SCHEMA_V1
        del key["layout"]
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()


def step_checks(d: PrototypeDesign, spec: clevis.ClevisSpec, joint: dict, tab_lever_mm: float) -> list[dict]:
    """The model's own stresses at the largest step of each load test, with the design's safety factor: a step the
    model cannot carry is not offered (``predictions`` refuses it). Hand rows only; they do not bound a real part."""
    mat, sf = clevis.MATERIALS[d.print_model.material], d.operating.safety_factor
    lever = joint["meta"]["stop_lever_mm"]
    arm = spec.cheek_mm / 2.0 + spec.axial_gap_mm + spec.tongue_mm / 4.0
    dia = min(printed_pins(spec))                           # the thinnest printed pin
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
    flap = flap_steps(spec)[-1]
    rows(f"pim eksenine paralel {flap:g} N", couple=flap * tab_lever_mm, keys=("cheek_root", "bearing_cheeks"))
    return out


def predictions(d: PrototypeDesign, spec: clevis.ClevisSpec, kit: dict, sweep: dict, joint: dict, contact_solution=None) -> dict:
    """``joint``: the full-blade joint (``clevis.build``). The reference case is the full outer blade's load: the
    specimen's short stub is never spun and its own mass is not the load the joint is sized for.
    ``contact_solution``: an optional FE summary of this joint ({force_n, tab_displacement_mm, source, checks,
    screening}); ``checks`` are ``fe_step_checks`` and a step they refuse is refused here."""
    sp = kit["specimen"]
    fr, pl = sp["meta"]["frame"], clevis.play(spec)
    ld = clevis.loads(joint, REFERENCE_RPM)
    lever = sp["meta"]["tab_lever_mm"]
    rows = clevis.strength(joint, ld)
    checks = step_checks(d, spec, joint, lever)
    over = [c for c in checks if not c["utilisation_with_safety_factor"] <= 1.0]
    if over:
        raise ValueError("Yük adımı modelin taşıyabildiğinin üstünde: " + "; ".join(f"{c['step']}: {c['label']}" for c in over))
    faults = contact_faults(contact_solution, clevis.identity(d, spec))
    if faults:                                               # a foreign solution, or a step the joint's own solution refuses
        raise ValueError("Temas çözümü pakete alınamadı: " + "; ".join(faults) + ".")
    if not TENSION_STEPS_METAL_PIN_N[-1] < ld["cf_force_n"]:
        raise ValueError("En büyük çekme adımı referans merkezkaç kuvvetinin altında değil.")
    acc = {"fold_min_deg": math.floor(sweep["clear_to_deg"] - JUDGEMENT["fold_margin_deg"]),
           "end_play_max_mm": pl["axial_float_mm"] + JUDGEMENT["end_play_margin_mm"],
           "play_growth_max_mm": JUDGEMENT["play_growth_max_mm"], "tension_residual_max_mm": JUDGEMENT["tension_residual_max_mm"],
           "basis": "katlanma ve eksenel boşluk eşiği modelden (katı tarama, yuva boşluğu) ve seçilmiş bir paydan; "
                    "boşluk artışı ve kalıcı uzama eşikleri seçilmiş değerlerdir (kumpas çözünürlüğünün birkaç katı)"}
    return {
        "schema": clevis.KIT_SCHEMA, "record_schema": SCHEMA, "kit_design_sha256": kit_identity(d, spec),
        "joint_sha256": clevis.identity(d, spec),
        "kit_design_name": f"{d.name}-{spec.name}",
        "design_sha256": d.identity, "evidence": EVIDENCE, "physical_qualification": False, "operating_envelope": None,
        "rpm_limit": None, "pin_diameters_mm": list(printed_pins(spec)), "coupon_steps_mm": [], "spec": asdict(spec),
        "geometry": {"knuckle_thickness_mm": spec.thickness_mm, "tongue_mm": spec.tongue_mm, "cheek_mm": spec.cheek_mm,
                     "slot_width_mm": spec.tongue_mm + 2.0 * spec.axial_gap_mm, "end_play_total_mm": pl["axial_float_mm"],
                     "rocking_deg": pl["rocking_deg"], "rocking_at_tab_total_mm": 2.0 * lever * math.tan(math.radians(pl["rocking_deg"])),
                     "hole_diameter_mm": spec.hole_diameter_mm, "lap_radius_mm": spec.lap_radius_mm,
                     "wall_radius_mm": spec.wall_radius_mm, "pin_length_mm": kit["pin_length_mm"],
                     "pin_under_head_to_groove_mm": kit["groove_mm"][0] - pin_hardware(spec).head_height_mm,
                     "pin_head_diameter_mm": pin_hardware(spec).head_diameter_mm, "pin_diameter_mm": spec.pin_diameter_mm,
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
                      "stop_steps_n": list(STOP_STEPS_N), "flap_steps_n": list(flap_steps(spec)),
                      "stop_moment_at_max_nmm": STOP_STEPS_N[-1] * lever, "flap_moment_at_max_nmm": flap_steps(spec)[-1] * lever,
                      "largest_tension_over_reference": TENSION_STEPS_METAL_PIN_N[-1] / ld["cf_force_n"],
                      "safety_factor": d.operating.safety_factor, "checks": checks,
                      "basis": "adımlar seçilmiş sabit değerlerdir; model her adımın en büyüğünü emniyet katsayısıyla denetler"},
        "contact_solution": contact_solution,
        "surface": {k: v for k, v in clevis.surface_report(d, spec).items() if k != "sections"},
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


# structural zones of a contact solution (``fe_cases.json``) and their names for the operator. Left out on purpose:
# the contact patches (compressive, mesh-bound), the pin, and the whole-part zones that hold the clamp and the load tab
FE_ZONES = {"tongue_hole_side": "dil deliği yanı", "tongue_net_hole_to_shoulder": "dil, delik ile omuz arası", "tongue_shoulder": "dil omzu",
            "tail_root": "stop kuyruğu kökü", "cheek_hole": "yanak deliği kenarı", "cheek": "yanak (delik dışı)", "cheek_root": "yanak kökü",
            "stop_wall": "çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk)"}


def fe_run_ok(r) -> bool:
    """A contact solution counts only when it converged and its reactions balance the load (force and moment) within 1 %."""
    eq = r.get("equilibrium") if isinstance(r, dict) else None
    return bool(isinstance(eq, dict) and r.get("converged") is True and "error" not in r
                and all(_finite(eq.get(k)) and abs(eq[k]) <= 0.01 for k in ("residual_force_ratio", "residual_moment_ratio")))


def fe_failure(r) -> tuple[str, str]:
    """Why a run has no solution, as far as its record says: ("solver", the message MAPDL logged) when it logged an
    error (for example a load step that did not converge), ("interrupted", "") when the process ended with no error
    logged (the record cannot say why: stopped from outside, out of memory, or a command it refused), ("other", text)
    for anything else. None of them is a result."""
    text = str((r or {}).get("error") or "") if isinstance(r, dict) else ""
    i = text.find("MAPDL errors:")
    if i < 0:
        return "other", text[:120]
    logged = text[i + len("MAPDL errors:"):].split("|")[0].strip()
    return ("interrupted", "") if logged in ("", "none logged") else ("solver", logged[:160])


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fe_allowable(fe: dict):
    """The in-plane exploratory allowable a contact-solution file declares (None when it declares none)."""
    allow = (((fe or {}).get("materials") or {}).get("exploratory_allowables") or {}).get("in_plane_mpa")
    return float(allow) if _finite(allow) and allow > 0 else None


def fe_peak(r: dict) -> dict | None:
    """Largest tensile principal stress of one run over the structural zones, with its zone and place. The two cheeks
    are one zone. A nodal peak at a sharp corner is mesh-bound: this is a screening value, not a section stress."""
    best = None
    for key, z in (r.get("stress") or {}).items():
        zone = key[:-4] if key.endswith(("_pos", "_neg")) else key
        s1 = (z or {}).get("s1")
        if zone in FE_ZONES and isinstance(s1, list) and s1 and _finite(s1[0]) and (best is None or s1[0] > best["s1_mpa"]):
            best = {"zone": zone, "label": FE_ZONES[zone], "s1_mpa": float(s1[0]), "at_mm": s1[1:4]}
    return best


def fe_screening(fe: dict | None, safety_factor: float = 2.0) -> dict | None:
    """Screening estimate from the contact solutions at the joint's own reference pin force: the highest tensile peak
    of the reference pull and (when it counts) the combined reference case, in whichever zone it lies, against the
    in-plane exploratory allowable; scaled with the speed squared. None without a counted reference pull, when that
    run was not solved at the stated reference force, or when the file declares no allowable."""
    runs = (fe or {}).get("runs")
    ref = ((fe or {}).get("derived") or {}).get("reference") or {}
    allow = _fe_allowable(fe)
    if not isinstance(runs, dict) or not fe_run_ok(runs.get(ref.get("pull_ref"))) or allow is None or not _finite(ref.get("pin_force_n")):
        return None
    force = (runs[ref["pull_ref"]].get("load") or {}).get("force_n")
    if not (isinstance(force, list) and len(force) == 3 and all(_finite(x) for x in force) and force[0] == 0.0 == force[2]
            and abs(force[1] - ref["pin_force_n"]) <= 0.01 * abs(ref["pin_force_n"])):
        return None                                          # the named run is not the pull at the reference force
    used = [ref["pull_ref"]] + (["combined_ref"] if fe_run_ok(runs.get("combined_ref")) else [])
    peaks = [{**p, "run": n} for n in used for p in [fe_peak(runs[n])] if p and p["s1_mpa"] > 0]
    if not peaks:
        return None
    best = max(peaks, key=lambda p: p["s1_mpa"])
    return {**best, "runs_used": used, "reference_pin_force_n": ref["pin_force_n"], "allowable_mpa": allow, "safety_factor": safety_factor,
            "rpm_screening": REFERENCE_RPM * math.sqrt(allow / (safety_factor * best["s1_mpa"]))}


def fe_step_checks(fe: dict | None, tab_lever_mm: float, safety_factor: float = 2.0, *, flap_n: float) -> list[dict]:
    """The largest step of each load test against this joint's contact solutions: the runs with that load in the
    base model (isotropic, friction 0.2, pilot-node load, large displacement, the pin at its nominal diameter; every
    one of these must be stated by the run), on the finest mesh on offer for each pin diameter; of those the highest
    tensile peak, and its share of the in-plane exploratory allowable. A step without such a run is listed with ``run`` None: unsolved,
    not passed. A sensitivity run (another fit, friction, material or boundary condition) never stands for a step.
    ``flap_n``: the kit's largest load along the pin (its test plan's)."""
    runs = (fe or {}).get("runs")
    allow = _fe_allowable(fe)
    if not isinstance(runs, dict) or allow is None:
        return []
    geo = fe.get("geometry") or {}
    nominal = {"steel": [geo.get("pin_diameter_mm")], "pla": list(geo.get("printed_pin_diameters_mm") or [])}

    def is_base(r):
        load, pin = r.get("load") or {}, r.get("pin") or {}
        return (fe_run_ok(r) and r.get("material_model") == "isotropic" and _finite(r.get("friction")) and abs(r["friction"] - 0.2) < 1e-9
                and isinstance(load.get("force_n"), list) and len(load["force_n"]) == 3 and all(_finite(x) for x in load["force_n"])
                and load.get("bc") == "pilot" and str((r.get("solver_settings") or {}).get("analysis", "")).startswith("static, large")
                and _finite(pin.get("diameter_mm")) and _finite((r.get("mesh") or {}).get("h_contact_mm"))
                and any(_finite(d) and abs(pin["diameter_mm"] - d) < 1e-6 for d in nominal.get(pin.get("material"), [])))
    base = {n: r for n, r in runs.items() if is_base(r)}
    stop_n = STOP_STEPS_N[-1]
    wanted = [(f"çekme {TENSION_STEPS_METAL_PIN_N[-1]:g} N, metal pim", "steel", (0.0, TENSION_STEPS_METAL_PIN_N[-1], 0.0)),
              (f"çekme {TENSION_STEPS_N[-1]:g} N, basılı pim", "pla", (0.0, TENSION_STEPS_N[-1], 0.0)),
              (f"stop {stop_n:g} N", "steel", (round(stop_n * tab_lever_mm) / tab_lever_mm, 0.0, 0.0)),
              (f"pim eksenine paralel {flap_n:g} N", "steel", (0.0, 0.0, flap_n))]
    out = []
    for step, pin, force in wanted:
        hits = [(n, r) for n, r in base.items() if (r.get("pin") or {}).get("material") == pin
                and all(abs(a - b) <= 0.02 for a, b in zip(r["load"]["force_n"], force)) and fe_peak(r)]
        if not hits:
            out.append({"step": step, "run": None, "utilisation_with_safety_factor": None})
            continue
        finest = {}                                          # per pin diameter: a finer mesh of another pin does not replace it
        for _, r in hits:
            dia = round(r["pin"]["diameter_mm"], 6)
            finest[dia] = min(finest.get(dia, math.inf), r["mesh"]["h_contact_mm"])
        n, r = max(((n, r) for n, r in hits if r["mesh"]["h_contact_mm"] == finest[round(r["pin"]["diameter_mm"], 6)]),
                   key=lambda x: fe_peak(x[1])["s1_mpa"])
        out.append({"step": step, "run": n, **fe_peak(r), "allowable_mpa": allow, "tab_along_load_mm": (r.get("tab") or {}).get("along_load_mm"),
                    "utilisation_with_safety_factor": safety_factor * fe_peak(r)["s1_mpa"] / allow})
    return out


def fe_refusals(contact_solution: dict | None) -> list[dict]:
    """The contact-solution step checks that exceed the allowable with the safety factor. An unsolved step (no
    figure) is not a refusal: the protocol and the page show it as unsolved, and the operator is told that the model
    says nothing about it. That is a choice: a step is refused on a result, never on the absence of one."""
    return [c for c in (contact_solution or {}).get("checks") or [] if c.get("utilisation_with_safety_factor") is not None
            and not c["utilisation_with_safety_factor"] <= 1.0]


def contact_summary(fe: dict | None, joint_sha256: str, tab_lever_mm: float, safety_factor: float, flap_n: float, source: str) -> dict | None:
    """What a package takes from its joint's contact solutions: the step checks, the screening figure and, from the
    very runs behind those checks, the tab displacement at the largest metal-pin pull and at the largest load along
    the pin. None when the file is not this joint's."""
    if not isinstance(fe, dict) or (fe.get("geometry") or {}).get("kit_sha256") != joint_sha256:
        return None
    checks = fe_step_checks(fe, tab_lever_mm, safety_factor, flap_n=flap_n)
    out = {"source": source, "joint_sha256": joint_sha256, "checks": checks, "screening": fe_screening(fe, safety_factor)}
    pull = next((c for c in checks if c["run"] and "metal" in c["step"]), None)
    if pull:
        out.update(force_n=TENSION_STEPS_METAL_PIN_N[-1], tab_displacement_mm=pull["tab_along_load_mm"])
    if checks and checks[-1]["run"]:
        out["flap"] = {"force_n": flap_n, "deflection_mm": checks[-1]["tab_along_load_mm"],
                       "note": "sıfırdan başlayan toplam sehim; pim ortalanmış, yuva boşluğu modelde"}
    return out


def contact_faults(contact_solution: dict | None, joint_sha256: str) -> list[str]:
    """Why a contact-solution summary may not go into this joint's package (empty: it may, or there is none)."""
    if contact_solution is None:
        return []
    out = [] if contact_solution.get("joint_sha256") == joint_sha256 else ["temas çözümü bu mafsalın kimliğine ait değil"]
    return out + [f"{c['step']}: {c['label']}, {c['s1_mpa']:.1f} MPa, temas çözümünün taşıyabildiğinin üstünde" for c in fe_refusals(contact_solution)]


def sweep_faults(sweep: dict) -> list[str]:
    """Why a specimen's fold sweep does not allow a package (empty: it does). Poses beyond the first contact cannot be
    reached, so an unresolved pose there does not count; it stays listed in the sweep."""
    out, first = [], sweep["first_contact_deg"]
    if sweep["open_overlap_mm3"] is None or sweep["open_overlap_mm3"] > clevis.OVERLAP_MM3:
        out.append(f"açık konumda örtüşme veya çözülemeyen poz ({sweep['open_overlap_mm3']})")
    if not sweep["stop_engages"]:
        out.append("stop devreye girmiyor")
    if first is None:
        out.append("katlanma aralığında ilk temas bulunamadı")
    reach = [a for a in sweep["failed_poses_deg"] if first is None or abs(a) <= first]
    if reach:
        out.append("serbest aralıkta çözülemeyen pozlar: " + ", ".join(f"{a:g}°" for a in reach))
    return out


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
    sweep = clevis.sweep_to_contact(sp, step_deg=2.0) if sweep is None else sweep
    faults = sweep_faults(sweep)
    if faults:
        raise ValueError("Numune modeli temiz değil, paket yazılmadı: " + "; ".join(faults) + ".")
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
                f"{tag}_pim_D{printed_pins(spec)[1]:.2f}": kit["posed"]["pin"]}
    for name, shape in assembly.items():
        b3d.export_step(shape, str(folder / "step" / f"{name}.step"))
        files.append(folder / "step" / f"{name}.step")
    files += _figures(d, spec, kit, sweep, folder)
    files += [_plate_preview(folder, "01A_kucuk_parcalar", "Plaka 01A — pimler ve klipsler (destek yok, brim yok)"),
              _plate_preview(folder, "01B_catal_ve_dil", "Plaka 01B — çatal (kenarı üzerinde) ve dil ("
                             + ("kenarı üzerinde" if spec.skin == "blended" else "düz") + "); destek yok, 3 mm brim")]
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
