"""'Prototip': the normal workflow for the printable 13-inch folding-propeller prototype (``pyfoldable.prototype``).

Inputs edit one ``PrototypeDesign``; the build, the candidate exploration and the manufacturing export run only on
their own button. Each stored result carries the design identity it belongs to: changed inputs mark it stale and hide
its views and downloads, and a failed action replaces the previous result (fail closed). This is manufacturing
geometry (B-rep solids) for an assembly and mechanism prototype, separate from the display mesh and the mechanical
model; nothing here claims physical qualification.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from pyfoldable.core.profile_catalog import PROJECT_AIRFOIL_IDS
from pyfoldable.prototype import (cad, checks, clevis, clevis_kit, design, explore, export, fit, loads, printed_pin,
                                  rotor_family, rotor_fe, strength, study)

from . import figure_style
from . import research_ui as rui

_BUILD, _EXPLORE, _EXPORT, _OFFSETS = "_proto_build", "_proto_explore", "_proto_export", "_proto_offsets"
_FIT, _FIT_ERROR, _KITGEN = "_proto_fit_record", "_proto_fit_error", "_proto_kitgen"
KITS = {  # committed measurement kits (predictions, record template, printing set, protocol); the first is the default
    "F1S": ("F1S · güçlendirilmiş bağlantı (basılacak kit)", Path("reports/prototype_13in_20261118/fit_kit_F1S")),
    "E": ("E · yazıcı kalibrasyonu", Path("reports/prototype_13in_20261118/fit_kit_E")),
    "B": ("B · referans", Path("reports/prototype_13in_20261118/fit_kit_B")),
}
KIT_FILES = ("README.md", "predictions.json", "fit_record_template.json", "design.json", "SHA256SUMS")
# temporary printed-pin demonstrator (hand trial; its observations never reach the metal-pin design)
PRINTED_PIN = Path("reports/prototype_13in_20261118/F1S_printed_pin_demo")
# each kit has its own identity, files and observations; the next specimen comes first
PRINTED_PIN_KITS = {"F1S-R1 · sıradaki numune (stop kökü bağlı, basılmadı)":
                    Path("reports/prototype_13in_20261118/F1S_R1_printed_pin_demo"),
                    "F1S · ilk baskı": PRINTED_PIN}
FIRST_PRINT = Path("reports/prototype_13in_20261118/joint_review_20261126/first_print_feedback.json")
OWNER_REPORT = "pyfoldable.prototype.owner_report/1"
# the clevis/tongue development: the engineer's original, the selected revision and the F1S-R1 reference are three
# identities with their own evidence
_P13 = Path("reports/prototype_13in_20261118")
ENGINEER = _P13 / "joint_review_20261126"
# each kit with its own study and contact solutions: nothing of one is shown under the other
SELECTED_CLEVIS = "CT4"                                  # the derivative selected in clevis_surface_strength_20261127
_READY = _P13 / "ct4_test_readiness_20261127"            # contact solutions with each body's own print (layer) axis
CLEVIS_KITS = {
    # the issued CT4_clevis_specimen stays in the repository unchanged; this is the later protocol of the same parts
    f"{SELECTED_CLEVIS} · seçilen türev (yüzeye uyumlu)": {
        "kit": _P13 / f"{SELECTED_CLEVIS}_clevis_specimen_p2", "study": _P13 / "clevis_surface_strength_20261127" / "clevis_study.json",
        "fe": _READY / f"fe_{SELECTED_CLEVIS.lower()}" / "fe_cases.json"},
    "CT1 · referans (plakalı, baskı bildirilmedi)": {
        "kit": _P13 / "CT1_clevis_specimen", "study": _P13 / "clevis_development_20261126" / "clevis_study.json",
        "fe": _P13 / "clevis_development_20261126" / "fe" / "fe_results.json",
        # the same contact model as the selected derivative's, for the comparison only (the kit's page shows its own record)
        "fe_cases": _READY / "fe_ct1" / "fe_cases.json"},
}
# one reported print of the selected derivative's parts (operator video): qualitative, nothing measured
CT4_PRINT = _P13 / "full_rotor_20261202" / "ct4_print_observation.json"
PRINT_OBSERVATION = "pyfoldable.prototype.print_observation/1"
# full-rotor candidates: the four dimensional families, the stored study and the solid records of retained candidates
FULL_ROTOR = _P13 / "full_rotor_20261202"
# the real-profile study: source-derived blade, its families, built candidates, contact summaries, slicer reference
REAL_PROFILE = _P13 / "real_profile_20261202"
# the same candidates under the complete external load, with the pin retained by contact, and the stop-tail root study
ROTOR_LOADS = _P13 / "rotor_loads_20261203"
SEAT_RETENTION = _P13 / "seat_retention_20261204"
_FR = "_proto_fr_study"
FR_FAMILIES = {"A": "A · 13 inç çaptır (D = 330,2 mm)", "B": "B · 13 inç yarıçaptır (R = 330,2 mm)",
               "C": "C · 13 inç sabit iç rotordur (h = 165,1 mm), dış kanat eklenir",
               "D": "D · tek taraftaki sabit bölüm 13 inçtir (h = 330,2 mm veya b + 330,2 mm)"}
FR_ORIGINS = {"shaft": "şaft merkezinden", "hub_edge": "göbek kenarından"}
FR_HARDWARE = {"ct4": "CT4 mafsalı olduğu gibi", "interface": "CT4 pim/dil/yanak arayüzü, düzlem ölçüleri ölçekli",
               "scaled": "mafsalın tamamı ölçekli"}
ENGINEER_VIEW, COMPARE_VIEW = "Mühendisin özgün konsepti (yalnız CAD değerlendirmesi)", "Karşılaştırma"
CLEVIS_VIEWS = (*CLEVIS_KITS, ENGINEER_VIEW, COMPARE_VIEW)
_CL, _CL_ERROR, _CL_BUILD = "_proto_cl_record", "_proto_cl_error", "_proto_cl_build"
PIN_STATUS = {"works": "takılıyor ve elle dönüyor", "unconfirmed": "doğrulanmadı", "does_not_fit": "girmedi"}
_PP, _PP_ERROR, _PP_BUILD = "_proto_pp_record", "_proto_pp_error", "_proto_pp_build"
FOLD_STEP_DEG = 10.0
MESH_TOL_MM, MESH_ANGLE_RAD = 0.3, 0.5
PROXIMAL, DISTAL, HARDWARE = "#4C78A8", "#E45756", figure_style.CONSTRUCTION

# (design path, label, min, max); the widget key is "proto_" + path
_INPUTS = {
    "Planform": (
        ("planform.diameter_mm", "Çap [mm]", 150.0, 600.0),
        ("planform.chord_scale", "Kord çarpanı", 0.2, 3.0),
        ("planform.twist_scale", "Burulma çarpanı", 0.0, 3.0),
        ("connection.hinge_radius_mm", "Menteşe yarıçapı r_j [mm]", 20.0, 300.0),
        ("planform.hinge_zone_mm", "Menteşe bölgesi iç yarı genişliği [mm] (0: yok)", 0.0, 150.0),
        ("planform.hinge_zone_outboard_mm", "Menteşe bölgesi dış yarı genişliği [mm] (boş: iç ile aynı)", 1.0, 150.0),
        ("planform.hinge_chord_factor", "Menteşe bölgesi kord çarpanı", 0.2, 1.5),
        ("planform.hinge_twist_factor", "Menteşe bölgesi burulma çarpanı", 0.2, 1.5),
    ),
    "Bağlantı (tek lug, tek pim)": (
        ("connection.axial_offset_mm", "Eksenel ofset δ = z_B − z_A [mm]", -30.0, 30.0),
        ("connection.lug_interface_z_mm", "Lug arayüz düzlemi z_i [mm] (boş: δ/2)", -30.0, 30.0),
        ("connection.pin_x_mm", "Pim x, çeyrek veterden [mm]", -30.0, 30.0),
        ("connection.pin_diameter_mm", "Pim Ø [mm] (katalog: 3, 4, 5)", 1.0, 10.0),
        ("connection.hole_clearance_mm", "Delik boşluğu, çapsal [mm]", 0.0, 1.0),
        ("connection.lug_thickness_proximal_mm", "Proksimal lug kalınlığı [mm] (boş: tam derinlik)", 0.5, 30.0),
        ("connection.lug_thickness_distal_mm", "Distal lug kalınlığı [mm] (boş: tam derinlik)", 0.5, 30.0),
        ("connection.lug_gap_mm", "Lug aralığı g [mm]", 0.0, 3.0),
        ("connection.boss_radius_mm", "Lug yarıçapı R_b [mm]", 1.0, 20.0),
        ("connection.relief_clearance_mm", "Boşaltma payı [mm]", 0.0, 5.0),
        ("connection.face_gap_mm", "Uç yüz aralığı [mm]", 0.0, 5.0),
        ("connection.nose_depth_mm", "Stop burnu derinliği [mm]", 0.5, 20.0),
        ("connection.nose_extension_mm", "Burun uzantısı, hücum kenarı önü [mm]", 0.0, 20.0),
        ("connection.pad_depth_mm", "Stop pedi derinliği [mm]", 0.5, 20.0),
        ("connection.stowed_angle_deg", "Gerekli katlanma (kapalı açı) [°]", -180.0, -1.0),
        ("connection.body_clearance_mm", "Gerekli gövde boşluğu [mm]", 0.0, 5.0),
    ),
    "Baskı": (
        ("print_model.infill_fraction", "Doluluk oranı", 0.05, 1.0),
        ("print_model.wall_mm", "Çevre duvarı [mm]", 0.2, 5.0),
        ("print_model.bed_mm.0", "Tabla x [mm]", 50.0, 1000.0),
        ("print_model.bed_mm.1", "Tabla y [mm]", 50.0, 1000.0),
        ("print_model.bed_mm.2", "Tabla z [mm]", 50.0, 1000.0),
    ),
    "Çalışma (sahip girdileri)": (
        ("operating.max_rpm", "Azami devir [RPM] (boş: verilmedi)", 100.0, 50000.0),
        ("operating.distal_thrust_n", "Distal itki [N] (boş: yok)", -200.0, 200.0),
        ("operating.distal_drag_n", "Distal sürükleme [N] (boş: yok)", -200.0, 200.0),
        ("operating.distal_aero_radius_mm", "Aero kuvvet yarıçapı [mm]", 0.0, 1000.0),
        ("operating.safety_factor", "Güvenlik katsayısı", 1.0, 10.0),
    ),
    "Göbek (yer tutucu)": (
        ("hub_radius_mm", "Göbek yarıçapı [mm]", 2.0, 100.0),
        ("hub_height_mm", "Göbek yüksekliği [mm]", 1.0, 100.0),
        ("hub_bore_mm", "Göbek deliği Ø [mm]", 0.5, 100.0),
    ),
}
_AXES = (  # (design path, label, options, default) of the exploration grid; empty selection: axis not varied
    ("connection.axial_offset_mm", "Ofset δ [mm]", tuple(x / 2 for x in range(6, 25)), (5.0, 5.5, 6.0)),
    ("planform.twist_scale", "Burulma çarpanı", (1.0, 0.8, 0.6, 0.45, 0.35, 0.25), (1.0, 0.6, 0.35)),
    ("connection.lug_thickness_proximal_mm", "Proksimal lug kalınlığı [mm] (isteğe bağlı)", (3.0, 4.0, 5.0, 6.0), ()),
    ("connection.lug_thickness_distal_mm", "Distal lug kalınlığı [mm] (isteğe bağlı)", (3.0, 4.0, 5.0, 6.0), ()),
    ("connection.pin_diameter_mm", "Pim Ø [mm] (isteğe bağlı)", (3.0, 4.0, 5.0), ()),
)
_PROTRUSIONS = (
    ("proximal_boss_below_surface_mm", "Proksimal lug, alt yüzeyin altında"),
    ("distal_boss_above_surface_mm", "Distal lug, üst yüzeyin üstünde"),
    ("head_below_proximal_surface_mm", "Pim kafası, proksimal alt yüzeyin altında"),
    ("clip_above_distal_surface_mm", "Segman, distal üst yüzeyin üstünde"),
    ("lug_midplane_offset_mm", "Lug orta düzlem aralığı"),
    ("stack_thickness_mm", "Lug yığını"),
)
_f = rui._fmt


def _key(path):
    return "proto_" + path


def _r(value, digits=2):
    return None if value is None else round(float(value), digits)


def _default(base, path):
    obj = base
    for part in path.split("."):
        obj = obj[int(part)] if part.isdigit() else getattr(obj, part)
    return obj


# ------------------------------------------------------------------------------------------------------ inputs
def _inputs(base) -> dict:
    values = {}
    for group, fields in _INPUTS.items():
        with st.expander(group, expanded=group.startswith("Bağlantı")):
            if group == "Planform":
                values["planform.profile_id"] = rui._choice(st.selectbox, "Katalog profili", PROJECT_AIRFOIL_IDS,
                                                            key=_key("planform.profile_id"), default=base.planform.profile_id)
            if group == "Baskı":
                values["print_model.material"] = rui._choice(st.radio, "Malzeme", tuple(design.MATERIALS), horizontal=True,
                                                             key=_key("print_model.material"), default=base.print_model.material)
            if group.startswith("Çalışma"):
                st.caption("Aero kuvvetleri mutlak değerlerdir ve yalnız sahibin azami devrinde uygulanır.")
            cols = st.columns(3)
            for i, (path, label, lo, hi) in enumerate(fields):
                values[path] = rui._field(cols[i % 3].number_input, label, _key(path), _default(base, path),
                                          min_value=lo, max_value=hi)
    return values


def _design(root, values):
    v = dict(values)
    plan = {k.split(".", 1)[1]: v.pop(k) for k in list(v) if k.startswith("planform.")}
    plan["hinge_zone_center_mm"] = v["connection.hinge_radius_mm"]          # the shaping zone follows the joint
    v["print_model.bed_mm"] = tuple(v.pop(f"print_model.bed_mm.{i}") for i in range(3))
    v["hardware"] = design.hardware_for_pin(v["connection.pin_diameter_mm"])   # the pin set follows the pin
    return design.with_changes(design.default_design(root, **plan), **v)


def _planes(d):
    (p0, p1), (q0, q1) = d.lug_bands_mm
    return (f"Düzlem A: z = 0 (proksimal kesitlerin çeyrek veter düzlemi) · Düzlem B: z = δ = {_f(d.connection.axial_offset_mm)} mm "
            f"(distal) · lug arayüzü z_i = {_f(d.interface_z_mm)} mm · proksimal lug [{_f(p0)}, {_f(p1)}] mm · distal lug "
            f"[{_f(q0)}, {_f(q1)}] mm · yığın {_f(d.stack_thickness_mm)} mm · lug orta düzlem aralığı "
            f"{_f(d.lug_midplane_offset_mm)} mm · delik Ø{_f(d.hole_diameter_mm)} mm · pim boyu {_f(d.pin_length_mm)} mm "
            "(kafa altından).")


def _load(params):
    """Exploration axes back into the editor: set the widget keys before they render (a button callback)."""
    from . import fold_cycle_ui
    for path, value in params.items():
        fold_cycle_ui._reset(_key(path), value)


# ------------------------------------------------------------------------------------------------ build action
def _mesh(shape):
    # OCC keeps the finer 0.05 mm sweep mesh on the shape, so a fresh copy is meshed coarser (~2k triangles per part)
    v, f = cad.tessellate(copy.deepcopy(shape), MESH_TOL_MM, MESH_ANGLE_RAD)
    return np.round(v, 2), f


def _printability(parts):
    outs = export.build_outputs(parts)
    return checks.printability(parts.design, {k: outs[k] for k in export.PRINTABLE})


def _build(d):
    """Explicit action: evaluate, printability (needs the printable solids) and the preview. Any failure is the result."""
    with st.spinner("Katılar kuruluyor, katlanma taranıyor, kütle/yük/basılabilirlik hesaplanıyor (≈ 20 s)…"):
        try:
            r = explore.evaluate(d)
            if "parts" in r and "sweep" in r:
                if "printability" not in r:
                    r["printability"] = _printability(r["parts"])
                r["figure"] = assembly_figure(r["parts"], r["sweep"])
        except Exception as exc:  # noqa: BLE001 - every core failure is shown; no stale success stays visible
            return {"identity": d.identity, "error": f"{type(exc).__name__}: {exc}"}
    return {"identity": d.identity, "result": r}


# ----------------------------------------------------------------------------------------------------- figures
def _rotate(v, pivot, deg):
    """The rotation of cad.Parts.distal_at: about the pin axis (parallel to +z), right-handed, in degrees."""
    t = math.radians(deg)
    x, y = v[:, 0] - pivot[0], v[:, 1] - pivot[1]
    return np.column_stack([pivot[0] + x * math.cos(t) - y * math.sin(t), pivot[1] + x * math.sin(t) + y * math.cos(t), v[:, 2]])


def _mesh_trace(v, f, color, name):
    return go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=color, name=name,
                     showlegend=True, flatshading=True, hoverinfo="name")


def assembly_figure(parts, sweep):
    """Deployed assembly and a client-side fold playback: the distal posed every FOLD_STEP_DEG to the stowed angle."""
    stowed = parts.design.connection.stowed_angle_deg
    angles = [float(a) for a in np.arange(0.0, stowed, -FOLD_STEP_DEG)] + [stowed]
    vd, fd = _mesh(parts.distal)
    meshes = [(_mesh(parts.proximal), PROXIMAL, "Proksimal + göbek")]
    meshes += [(_mesh(s), HARDWARE, f"Donanım: {name}") for name, s in parts.hardware.items()]
    static = [_mesh_trace(*m, color, name) for m, color, name in meshes]
    clear = sweep["clear_travel_deg"]
    # one fixed scene box over every pose, so the playback does not rescale from frame to frame
    pts = np.vstack([m[0] for m, _, _ in meshes] + [_rotate(vd, parts.pin_axis, a) for a in angles])
    lo, hi = pts.min(axis=0) - 2.0, pts.max(axis=0) + 2.0
    box = (hi - lo) / (hi - lo).max()

    def distal(a):
        return _mesh_trace(_rotate(vd, parts.pin_axis, a), fd, DISTAL, "Distal")

    def title(a):
        return f"θ = {a:g}° · " + ("açık katlanma içinde" if -a <= clear else f"açık katlanmanın ({clear:.0f}°) ötesinde: temas/çakışma")
    # frames named by index: a stowed angle off the 10° grid must not share a name with the last grid pose
    frames = [go.Frame(data=[distal(a)], traces=[0], name=str(k), layout=dict(title_text=title(a))) for k, a in enumerate(angles)]
    still = dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))
    play = dict(mode="immediate", frame=dict(duration=400, redraw=True), transition=dict(duration=0), fromcurrent=True)
    fig = go.Figure(data=[distal(0.0), *static], frames=frames)
    fig.update_layout(
        height=620, title_text=title(0.0), margin=dict(l=0, r=0, t=40, b=90),
        legend=dict(x=0, y=1, xanchor="left", yanchor="top"),
        scene=dict(aspectmode="manual", aspectratio=dict(x=float(box[0]), y=float(box[1]), z=float(box[2])),
                   camera=dict(eye=dict(x=0.55, y=-0.45, z=0.55)),
                   xaxis=dict(title="x [mm] (veter)", range=[float(lo[0]), float(hi[0])], autorange=False, nticks=5),
                   yaxis=dict(title="y [mm] (açıklık)", range=[float(lo[1]), float(hi[1])], autorange=False),
                   zaxis=dict(title="z [mm] (mil, itki +z)", range=[float(lo[2]), float(hi[2])], autorange=False,
                              nticks=4)),
        updatemenus=[dict(type="buttons", showactive=False, direction="left", x=0, y=0, xanchor="left", yanchor="top",
                          buttons=[dict(label="▶", method="animate", args=[None, play]),
                                   dict(label="❚❚", method="animate", args=[[None], still])])],
        sliders=[dict(x=0.12, len=0.88, y=0, yanchor="top", currentvalue=dict(prefix="θ = ", suffix="°"),
                      steps=[dict(method="animate", label=f"{a:g}", args=[[f.name], still]) for f, a in zip(frames, angles)])])
    return fig


def clearance_figure(sw):
    th = sw["angles_deg"]

    def finite(ys):
        return [y if math.isfinite(y) else None for y in ys]
    fig = go.Figure([
        go.Scatter(x=th, y=finite(sw["gap_mm"]), name="Nominal boşluk", line=dict(color=figure_style.SERIES[0])),
        go.Scatter(x=th, y=finite(sw["gap_play_mm"]), name="En kötü oynama ile", line=dict(color=figure_style.SERIES[1], dash="dash")),
        go.Scatter(x=th, y=finite(sw["nose_gap_mm"]), name="Stop burnu boşluğu", line=dict(color=figure_style.SERIES[2])),
    ])
    fig.add_hline(y=sw["body_clearance_mm"], line=dict(color=figure_style.CONSTRUCTION, dash="dot"),
                  annotation_text="gerekli boşluk", annotation_position="bottom left")
    fig.add_vline(x=-sw["required_travel_deg"], line=dict(color=figure_style.CONSTRUCTION, dash="dot"),
                  annotation_text="gerekli katlanma", annotation_position="bottom right")
    fig.add_vline(x=-sw["clear_travel_deg"], line=dict(color=figure_style.ACCENT),
                  annotation_text="açık katlanma", annotation_position="top right")
    if sw.get("folded_stop_deg") is not None:
        fig.add_vline(x=-sw["folded_stop_deg"], line=dict(color=figure_style.SERIES[3], dash="dash"),
                      annotation_text="katlanmış stop (burun teması)", annotation_position="top left")
    fig.update_layout(height=430, xaxis_title="Katlanma açısı θ [°] (geri katlanma −)",
                      yaxis_title="Düşey boşluk [mm] (− girişim)")
    return fig


# ------------------------------------------------------------------------------------------------ result views
def _clearance(sw):
    rui._plot(clearance_figure(sw), "proto_clearance")
    stop = "yok (180° içinde)" if sw.get("folded_stop_deg") is None else f"{_f(sw['folded_stop_deg'], 0)}°"
    st.markdown(
        f"**Açık katlanma:** {_f(sw['clear_travel_deg'], 0)}° / gerekli {_f(sw['required_travel_deg'], 0)}° · gövdeler "
        f"{_f(sw['body_clear_to_deg'], 0)}°’ye kadar açık · katlanmış stop (burun teması): {stop}  \n"
        f"**En küçük boşluk:** {_f(sw['min_gap_mm'])} mm @ {_f(sw['min_gap_angle_deg'], 0)}° · en kötü oynama ile "
        f"{_f(sw['min_gap_play_mm'])} mm @ {_f(sw['min_gap_play_angle_deg'], 0)}°  \n"
        f"**Gereken ofset:** nominal ≈ {_f(sw['required_offset_mm'], 1)} mm · oynama ile ≈ "
        f"{_f(sw['required_offset_with_play_mm'], 1)} mm (açıktan tahmin; o ofsette yeniden oluşturup doğrulayın)")
    k = sw["angles_deg"].index(sw["min_gap_angle_deg"]) if sw["min_gap_angle_deg"] in sw["angles_deg"] else None
    where = sw["where"][k] if k is not None else None
    if where:
        st.markdown(f"**Belirleyici nokta:** x {_f(where[0], 1)} mm, y {_f(where[1], 1)} mm (pimden {_f(where[2], 1)} mm), "
                    f"{_f(-sw['min_gap_angle_deg'], 0)}° katlanmada: distal alt yüzeyi proksimal üst yüzeyine en yakın.")
    p = sw["play"]
    if sw.get("min_gap_transferred_mm") is not None:
        st.markdown(f"**Aktarılmış ölçümle (yalnız keşif, karar değil):** en küçük boşluk "
                    f"{_f(sw['min_gap_transferred_mm'])} mm · gereken ofset ≈ {_f(sw['required_offset_transferred_mm'], 1)} mm "
                    f"({p['transferred']['source']}).")
    st.caption(f"Karar oynaması: {p.get('source', 'model')}. Eğilme {_f(p['tilt_deg'])}° ({p['tilt_limited_by']}), uç sarkması "
               f"{_f(p['tip_droop_mm'])} mm; radyal {_f(p['radial_play_mm'])} mm, eksenel {_f(p['axial_play_mm'])} mm. "
               f"Yöntem: {sw['method']}. En küçük boşluk ve gereken ofset yalnız gerekli katlanma aralığını kapsar.")


def _alignment(al):
    a, b, c = st.columns(3)
    a.metric("Basamak δ [mm]", _f(al["step_mm"]))
    b.metric("Uç yüz aralığı [mm]", _f(al["face_gap_mm"]))
    c.metric("Burun, hücum kenarı önünde [mm]", _f(al["nose_ahead_of_le_mm"]))
    st.dataframe([{"Açık konumda": label, "Değer [mm]": _r(al[k], 3)} for k, label in _PROTRUSIONS],
                 hide_index=True, **figure_style.dataframe_width_kwargs())
    st.caption(f"Pim donanımı boşaltma yarıçapı (R {_f(al['relief_radius_mm'])} mm) içinde: "
               f"{'evet' if al['hardware_inside_relief'] else 'hayır'}.")


def envelope_figures(d, sw):
    """Deployed joint seen from the tip, folded plan envelope and the offset each required travel would need."""
    al, env, curve = study.alignment_sections(d), study.envelope(d, sw), study.required_by_travel(d, sw)
    side = go.Figure()
    for key, color, name in (("proximal", PROXIMAL, "Proksimal uç kesiti (z = 0)"),
                             ("distal", DISTAL, "Distal kök kesiti (z = δ)")):
        side.add_trace(go.Scatter(x=al[key][:, 0], y=al[key][:, 1], fill="toself", name=name, line=dict(color=color)))
    for key, color in (("lug_proximal", PROXIMAL), ("lug_distal", DISTAL)):
        x0, x1, z0, z1 = al[key]
        side.add_shape(type="rect", x0=x0, x1=x1, y0=z0, y1=z1, line=dict(color=color, dash="dash"))
    px, zb, zt = al["pin"]
    side.add_trace(go.Scatter(x=[px, px], y=[zb, zt], name="Pim seti", line=dict(color=HARDWARE, width=5)))
    for z, label in ((0.0, "düzlem A"), (al["delta_mm"], "düzlem B")):
        side.add_hline(y=z, line=dict(color=figure_style.CONSTRUCTION, dash="dot"), annotation_text=label)
    xs = np.concatenate([al["proximal"][:, 0], al["distal"][:, 0]])
    side.update_layout(height=420, xaxis_title="x, veter [mm] (hücum kenarı solda)", yaxis_title="z, şaft [mm]")
    side.update_xaxes(range=[float(xs.min()) - 3.0, float(xs.max()) + 6.0], constrain="domain")
    side.update_yaxes(scaleanchor="x")
    plan = go.Figure([
        go.Scatter(x=env["proximal"][:, 0], y=env["proximal"][:, 1], fill="toself", name="Proksimal", line=dict(color=PROXIMAL)),
        go.Scatter(x=env["distal"][:, 0], y=env["distal"][:, 1], name="Distal, açık", line=dict(color=DISTAL, dash="dot")),
        go.Scatter(x=env["folded"][:, 0], y=env["folded"][:, 1], fill="toself", name=f"Distal, {abs(env['fold_deg']):.0f}° katlı",
                   line=dict(color=DISTAL)),
    ])
    t = np.linspace(0.0, 2.0 * np.pi, 181)
    for r, dash, name in ((env["deployed_radius_mm"], "dot", "Açık uç dairesi"),
                          (env["folded_radius_mm"], "solid", f"Katlı zarf R {env['folded_radius_mm']:.0f} mm")):
        plan.add_trace(go.Scatter(x=r * np.cos(t), y=r * np.sin(t), name=name,
                                  line=dict(color=figure_style.CONSTRUCTION, dash=dash, width=1)))
    if env["critical"]:
        plan.add_trace(go.Scatter(x=[env["critical"][0]], y=[env["critical"][1]], mode="markers",
                                  name=f"Belirleyici temas ({abs(env['critical_angle_deg']):.0f}°)",
                                  marker=dict(symbol="star", size=13, color=figure_style.ACCENT)))
    plan.update_layout(height=680, xaxis_title="x [mm]", yaxis_title="y, açıklık [mm]")
    plan.update_xaxes(range=[-90, 90], constrain="domain")
    plan.update_yaxes(range=[-10, 175], scaleanchor="x")
    need = go.Figure([go.Scatter(x=[c["travel_deg"] for c in curve], y=[c["required_mm"] for c in curve], name="Nominal"),
                      go.Scatter(x=[c["travel_deg"] for c in curve], y=[c["required_with_play_mm"] for c in curve],
                                 name="Boşlukla", line=dict(dash="dash"))])
    need.add_hrect(y0=5.0, y1=6.0, fillcolor=figure_style.SERIES[0], opacity=0.15, line_width=0,
                   annotation_text="sahip hedefi 5–6 mm")
    need.update_layout(height=360, xaxis_title="Gerekli katlanma [°]", yaxis_title="Gereken ofset [mm]")
    return side, plan, need


def _envelope(d, sw):
    side, plan, need = envelope_figures(d, sw)
    b = study.offset_budget(d, sw)
    st.markdown(f"**Açık hizalama:** basamak δ {_f(d.connection.axial_offset_mm)} mm; menteşe kesitinin düşey yüksekliği "
                f"{_f(b['section_height_mm'])} mm (kord {_f(b['chord_mm'])} mm, burulma {_f(b['twist_deg'], 1)}°, yerel hatve "
                f"{_f(b['pitch_at_joint_in'])} in; 0,75R hatvesi {_f(b['pitch_075R_in'])} in).")
    rui._plot(side, "proto_alignment_side")
    rui._plot(plan, "proto_envelope_plan")
    st.markdown(f"**Gereken ofset bütçesi:** gereken {_f(b['required_mm'], 1)} mm = mekanizma tabanı "
                f"{_f(b['mechanism_floor_mm'], 1)} mm (kesit kalınlığı + gerekli boşluk; düz kanatta bile) + kanat payı "
                f"{_f(b['blade_term_mm'], 1)} mm (menteşe çevresindeki kesitlerin kord × sin β yüksekliği). Boşlukla "
                f"{_f(b['required_with_play_mm'], 1)} mm ({sw['play'].get('source', 'model')}).")
    rui._plot(need, "proto_offset_by_travel")
    dims = study.folded_dimensions(d, sw)
    st.markdown(f"**Katlı ölçüler** (tüm kanatlar, aerodinamik dış hatlar; stop burnu menteşede hücum kenarının ≈ "
                f"{_f(d.connection.nose_extension_mm, 0)} mm önüne çıkar). Açık çap {_f(2 * d.planform.tip_radius_mm, 1)} mm.")
    st.dataframe([{"Katlanma [°]": r["fold_deg"], "Katlanmış stop izin veriyor": "evet" if r["reachable"] else "hayır",
                   "Zarf çapı [mm]": _r(r["envelope_diameter_mm"], 1), "Boy, kanat ekseni [mm]": _r(r["length_mm"], 1),
                   "En [mm]": _r(r["width_mm"], 1),
                   "Çap küçülmesi": f"{max(0.0, 1 - r['envelope_diameter_mm'] / (2 * d.planform.tip_radius_mm)):.0%}",
                   "Gereken ofset [mm]": "—" if r["required_offset_mm"] is None else f"{r['required_offset_mm']:.1f}",
                   "Boşlukla [mm]": "—" if r["required_offset_with_play_mm"] is None
                   else f"{r['required_offset_with_play_mm']:.1f}"} for r in dims],
                 hide_index=True, **figure_style.dataframe_width_kwargs())
    st.caption("Belirleyici temas genellikle distal firar kenarı kökünün proksimal hücum kenarı bölgesinin üstünden "
               "geçtiği yerdir (pimden yaklaşık bir veter içeride). Pim konumu bunu az değiştirir; pimi geri almak "
               "merkezkaç oturmasını kaldırır.")


def _mass(mp):
    st.dataframe([{"Parça": label, "Kütle [g]": _r(mp[k].mass_g), **{f"CG {a} [mm]": _r(c) for a, c in zip("xyz", mp[k].cg_mm)},
                   "Yöntem": mp[k].method}
                  for k, label in (("proximal", "Proksimal + göbek sektörü"), ("distal", "Distal"), ("pin_set", "Pim seti"),
                                   ("blade", "Kanat (toplam)"))],
                 hide_index=True, **figure_style.dataframe_width_kwargs())
    st.markdown("**FoldMechanism eşdeğeri** (dynamics.fold_cycle: katı distal, pim etrafında)")
    st.json(mp["fold"], expanded=True)
    st.caption(f"Veter yönünde CG ofseti {_f(mp['fold']['chordwise_cg_offset_mm'])} mm (+: pimin arkasında); açık stop "
               "momentini belirler. fold_cycle v1 CG’yi pimden geçen açıklık çizgisine koyar ve bu ofseti temsil edemez. "
               "Basılı parçalar tartılana kadar tahmin.")


def _loads(r):
    d, parts, mp = r["design"], r["parts"], r["mass"]
    o = d.operating
    cases = {f"{rpm:.0f} RPM (varsayımsal)": loads.deployed(mp["distal"], d, parts.meta, rpm) for rpm in o.what_if_rpm}
    owner = loads.owner_case(mp["distal"], d, parts.meta)
    if owner is None:
        st.warning("Sahibin azami devri verilmedi: aşağıdaki devirler varsayımsal (what-if) değerlerdir, bir çalışma "
                   "noktası değildir.")
    else:
        cases[f"{o.max_rpm:.0f} RPM (sahibin azami devri{', aero dahil' if owner['aero_included'] else ''})"] = owner
    st.dataframe([{"Durum": k, "Merkezkaç [N]": _r(math.hypot(*L["centrifugal_force_n"][:2]), 1),
                   "Stop kuvveti [N]": _r(L["stop_force_n"], 1), "Pim kuvveti, düzlem içi [N]": _r(L["pin_force_inplane_n"], 1),
                   "Kuvvet çifti, düzlem içi [N·mm]": _r(L["pin_couple_inplane_nmm"], 0),
                   "Stopa oturuyor": "evet" if L["seated"] else "hayır", "Açma momenti [N·mm]": _r(L["deploy_moment_nmm"], 0)}
                  for k, L in cases.items()], hide_index=True, **figure_style.dataframe_width_kwargs())
    labels = tuple(cases)
    default = labels[-1] if owner is not None else next(
        (k for k in labels if k.startswith(f"{explore.REFERENCE_RPM:.0f} ")), labels[0])
    pick = rui._choice(st.selectbox, "Dayanım kontrolleri için devir", labels, key="proto_loads_rpm", default=default)
    rows = strength.checks(cases[pick], d, parts.meta)
    st.dataframe([{"Kontrol": x["label"], "Gerilme [MPa]": _r(x["stress_mpa"]), "İzin verilen [MPa]": _r(x["allowable_mpa"], 1),
                   f"Pay (GK {o.safety_factor:g})": _r(x["margin"]), "Devir sınırı [RPM]": _r(x["rpm_limit"], 0),
                   "Kaynak": x["source"]} for x in rows], hide_index=True, **figure_style.dataframe_width_kwargs())
    gov = strength.governing(rows)
    if gov is not None:
        st.markdown(f"**Belirleyici kontrol:** {gov['label']} · devir sınırı ≈ {gov['rpm_limit']:.0f} RPM "
                    f"(güvenlik katsayısı {o.safety_factor:g})")
    else:
        st.caption("Aero kuvvetleri dahil: kuvvetler mutlak verildiği için devirle ölçekleme ve devir sınırı yok.")
    st.caption(strength.SCOPE)


def _export(parts, evaluation=None):
    """Explicit action: every manufacturing output into a temporary folder, returned as one zip with its file sums."""
    d = parts.design
    name = f"{d.name}_{d.identity[:8]}"
    with st.spinner("Üretim dosyaları yazılıyor (≈ 30–60 s)…"):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / name
                out = export.export_candidate(parts, folder, evaluation)
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                    for p in sorted(folder.rglob("*")):
                        if p.is_file():
                            z.write(p, f"{name}/{p.relative_to(folder).as_posix()}")
                summary = (folder / "summary.md").read_text(encoding="utf-8")
        except Exception as exc:  # noqa: BLE001 - a failed export is shown and no earlier package is offered
            return {"identity": d.identity, "error": f"{type(exc).__name__}: {exc}"}
    return {"identity": d.identity, "zip": buf.getvalue(), "name": name + ".zip", "files": out["files"], "summary": summary}


def _export_section(parts, evaluation=None):
    st.markdown("**Üretim dosyaları**")
    st.caption("STEP/STL/3MF parçalar (mm), açık ve katlanmış montaj STEP’i, montaj resmi PDF/SVG, summary.md, "
               "assembly_instructions.md, hardware_list.csv, report.json, README.md ve SHA256SUMS; tek zip.")
    if st.button("Üretim dosyalarını hazırla", key="proto_export"):
        st.session_state[_EXPORT] = _export(parts, evaluation)
    ex = st.session_state.get(_EXPORT)
    if ex is None or ex["identity"] != parts.design.identity:
        return
    if "error" in ex:
        st.error("Üretim dosyaları hazırlanamadı: " + ex["error"])
        return
    st.download_button("Üretim paketini indir (.zip)", ex["zip"], ex["name"], "application/zip", key="proto_download")
    st.dataframe([{"Dosya": n, "SHA-256": h} for h, n in ex["files"]], hide_index=True,
                 **figure_style.dataframe_width_kwargs())
    with st.expander("summary.md"):
        st.markdown(ex["summary"])


def _results(r):
    d = r["design"]
    if "parts" not in r:
        st.error("Geometri kurulamadı: " + " · ".join(r["reasons"]))
        return
    if not {"sweep", "mass", "loads", "strength", "printability", "figure"} <= r.keys():
        st.error("Kontroller tamamlanamadı: " + (" · ".join(r["reasons"]) or "bilinmeyen hata"))
        return
    failed = [x["check"] for x in r["printability"] if not x["ok"]]
    st.markdown(f"**Kontrol sonucu:** {'uygun' if r['eligible'] and not failed else 'uygun değil'} · kimlik `{d.identity[:12]}`")
    for reason in r["reasons"]:
        st.warning(reason)
    if failed:
        st.warning("Basılabilirlik kontrolü geçmedi: " + " · ".join(failed))
    tabs = st.tabs(("3B montaj", "Katlanma açıklığı", "Açık hizalama ve katlı zarf", "Kütle", "Yükler ve dayanım",
                    "Basılabilirlik"))
    with tabs[0]:
        st.caption("Mavi proksimal (göbek ile), kırmızı distal, gri pim seti; oynatma distali pim etrafında "
                   f"{FOLD_STEP_DEG:.0f}°’lik adımlarla kapalı açıya kadar döndürür. Önizleme ağı kabadır; ölçüler katılardan.")
        rui._plot(r["figure"], "proto_assembly")
    with tabs[1]:
        _clearance(r["sweep"])
    with tabs[2]:
        _alignment(r["alignment"])
        _envelope(d, r["sweep"])
    with tabs[3]:
        _mass(r["mass"])
    with tabs[4]:
        _loads(r)
    with tabs[5]:
        st.dataframe([{"Kontrol": x["check"], "Değer": x["value"], "Sonuç": "uygun" if x["ok"] else "UYGUN DEĞİL",
                       "Not": x["note"]} for x in r["printability"]], hide_index=True, **figure_style.dataframe_width_kwargs())
    _export_section(r["parts"], r)


# ------------------------------------------------------------------------------------------------- exploration
def _explore(d, root, axes):
    bar = st.progress(0.0, text="Adaylar değerlendiriliyor…")

    def progress(i, n, params):
        bar.progress(i / n, text=f"Aday {i + 1}/{n}: " + ", ".join(f"{k.split('.')[-1]} {v}" for k, v in params.items()))
    try:
        out = explore.run(d, root, axes, progress=progress)
        params = [p for p, _ in out["results"]]
        # the table stays current for its base and for any of its candidates loaded into the editor
        current = {d.identity} | {explore.candidate_design(d, root, p).identity for p in params}
    except Exception as exc:  # noqa: BLE001 - a failed exploration replaces the previous table
        return {"identity": d.identity, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bar.empty()
    return {"identity": d.identity, "current": current, "rows": out["rows"], "alternatives": out["alternatives"],
            "params": params, "reference_rpm": out["reference_rpm"], "owner_rpm": d.operating.max_rpm is not None}


def _exploration(root, d, errors):
    st.subheader("Aday keşfi")
    st.caption("Ofset ve planform (isteğe bağlı lug ve pim) ızgarası: her aday için katılar, tam katlanma açıklığı, "
               "hizalama ve kütle; uygun adaylar için referans devirde yük ve dayanım. Elenen adaylar gerekçeleriyle "
               "tabloda kalır. Sonuç bir seçenek tablosudur, tek bir optimum değildir.")
    axes = {}
    cols = st.columns(len(_AXES))
    for col, (path, label, options, default) in zip(cols, _AXES):
        key = _key("axis_" + path)
        chosen = rui._remember(key, col.multiselect(label, options, default=list(rui._seed(key, list(default))), key=key))
        if chosen:
            axes[path] = list(chosen)
    n = math.prod(len(v) for v in axes.values()) if axes else 0
    st.caption(f"{n} aday · üst sınır {explore.MAX_CANDIDATES} · aday başına ≈ 15 s")
    if n > explore.MAX_CANDIDATES:
        st.warning("Aday sayısı üst sınırı aşıyor; eksenleri daraltın.")
    if st.button("Adayları değerlendir", key="proto_explore", disabled=bool(errors) or not 0 < n <= explore.MAX_CANDIDATES):
        st.session_state[_EXPLORE] = _explore(d, root, axes)
    ex = st.session_state.get(_EXPLORE)
    if ex is not None:
        _candidates(ex, d)
    if st.button("Gerekli ofset tablosunu hesapla (6 planform, ≈ 12 değerlendirme, birkaç dakika)", key="proto_offsets",
                 disabled=bool(errors)):
        with st.spinner("Her planform için gereken ofset hesaplanıp o ofsette yeniden kontrol ediliyor…"):
            try:
                st.session_state[_OFFSETS] = {"identity": d.identity, "rows": explore.required_offset_table(d, root)}
            except Exception as exc:  # noqa: BLE001
                st.session_state[_OFFSETS] = {"identity": d.identity, "error": f"{type(exc).__name__}: {exc}"}
    off = st.session_state.get(_OFFSETS)
    if off is not None and off["identity"] == d.identity:
        if "error" in off:
            st.error("Gerekli ofset tablosu hesaplanamadı: " + off["error"])
        else:
            st.dataframe([{**x, "error": " · ".join(x["error"])} if "error" in x else x for x in off["rows"]],
                         hide_index=True, **figure_style.dataframe_width_kwargs())


def _candidates(ex, d):
    if "error" in ex:
        st.error("Keşif çalıştırılamadı: " + ex["error"])
        return
    if d.identity not in ex["current"]:
        st.warning(f"Girdiler değişti: aday tablosu (taban kimlik {ex['identity'][:8]}) güncel değil ve gizlendi; "
                   "adayları yeniden değerlendirin.")
        return
    st.caption(f"Yük ve dayanım sütunları referans devirde: {ex['reference_rpm']:.0f} RPM"
               + ("" if ex["owner_rpm"] else " (varsayımsal; sahibin azami devri verilmedi)")
               + "; aero kuvvetleri dahil değil (yalnız merkezkaç).")
    st.dataframe([{"#": i + 1, **row} for i, row in enumerate(ex["rows"])], hide_index=True,
                 **figure_style.dataframe_width_kwargs())
    params = ex["params"]

    def show(i):
        if not isinstance(i, int) or not 0 <= i < len(params):
            return str(i)       # Streamlit 1.40 AppTest passes the formatted label back
        return (f"#{i + 1} · " + ", ".join(f"{k.split('.')[-1]} {v}" for k, v in params[i].items())
                + (" · uygun" if ex["rows"][i]["uygun"] else " · elendi"))
    if ex["alternatives"]:
        st.markdown("**Seçenekler (uygun adaylar arasından)**")
        st.dataframe([{"Seçenek": a["label"], "Aday": show(params.index(a["params"])) if a["params"] in params else str(a["params"]),
                       "Kimlik": a["identity"], "Tekrar": "evet" if a["duplicate"] else "hayır"} for a in ex["alternatives"]],
                     hide_index=True, **figure_style.dataframe_width_kwargs())
    else:
        st.info("Uygun aday yok: gerekçeler tabloda.")
    pick = rui._choice(st.selectbox, "Düzenleyiciye yüklenecek aday", tuple(range(len(params))), key="proto_candidate",
                       default=0, display=show)
    st.button("Seçili adayın parametrelerini düzenleyiciye yükle", key="proto_load", on_click=_load, args=(params[pick],),
              help="Yalnız keşif eksenlerinin değerleri yüklenir; sonra geometriyi yeniden oluşturun.")


# ------------------------------------------------------------------------------------------- measurement record
@st.cache_data(show_spinner=False, max_entries=4)
def _kit_zip(folder: str, sums: str) -> bytes:
    """Printing set and protocol of a kit (3MF, README, predictions, record template, design, SHA-256 sums); STEP and
    STL copies stay out (large, regenerable). ``sums`` keys the cache to the kit's content."""
    return _zip_kit(Path(folder))


def _zip_kit(base: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in [*(base / n for n in KIT_FILES), *sorted((base / "3mf").glob("*.3mf"))]:
            if f.is_file():
                z.write(f, f"{base.name}/{f.relative_to(base).as_posix()}")
    return buf.getvalue()


def _measurement(root: Path, d):
    st.subheader("Ölçüm prototipi (delik kuponu ve kısa uyum çifti)")
    st.caption("Kupon ve uyum çifti pim geçmesi, eksenel/eğilme boşluğu, sürtünme ve stop oturması için basılıp ölçülür; "
               "bir kiti seçmek o adayı güçlü pervane olarak seçmez. Bir kitin ölçümü yalnız kendi tasarımı için doğrudan "
               "kanıttır; başka tasarıma uygulanınca aktarılmış sayılır (yalnız keşif, karar en kötü durum modelinde).")
    st.caption("Düzenleyicideki tasarım kitlerden farklıysa (ör. başka bir δ), ölçüm ancak kendi uyum çiftiyle doğrudan "
               "kanıt olur:")
    if st.button("Bu tasarımın ölçüm kitini oluştur (≈ 1–2 dk)", key="proto_kitgen", disabled=bool(design.validate(d))):
        st.session_state[_KITGEN] = _make_kit(d)
    gen = st.session_state.get(_KITGEN)
    if gen is not None:
        if gen["identity"] != d.identity:
            st.warning("Girdiler değişti: oluşturulan ölçüm kiti bu tasarıma ait değil ve gizlendi; yeniden oluşturun.")
        elif "error" in gen:
            st.error("Ölçüm kiti oluşturulamadı: " + gen["error"])
        else:
            st.download_button(f"{gen['name']}.zip indir", gen["zip"], f"{gen['name']}.zip", "application/zip",
                               key="proto_kitgen_zip")
    generated = gen is not None and gen["identity"] == d.identity and "pred" in gen
    options = {**{k: v[0] for k, v in KITS.items()}, **({"G": "Bu tasarım için oluşturulan kit"} if generated else {})}
    choice = rui._choice(st.radio, "Ölçüm kiti", tuple(options), horizontal=True, key="proto_fit_kit", default=next(iter(options)),
                         display=lambda k: options.get(k, str(k)))
    if choice == "G":
        pred, tpl, kit = gen["pred"], fit.template(gen["pred"]), Path(gen["name"])
    else:
        kit = Path(root) / KITS[choice][1]
        try:
            pred = json.loads((kit / "predictions.json").read_text(encoding="utf-8"))
            tpl = (kit / "fit_record_template.json").read_text(encoding="utf-8")
            sums = (kit / "SHA256SUMS").read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            st.info(f"Ölçüm kiti bulunamadı ({type(exc).__name__}).")
            return
    tp, td = pred["lug_thicknesses_mm"]
    st.caption(f"Kit {pred['kit_design_name']} (kimlik {pred['kit_design_sha256'][:12]}): lug {_f(tp)} / {_f(td)} mm, "
               f"uyum çifti delik boşlukları {', '.join(_f(c) for c in pred['fit_pair_clearances_mm'])} mm, yük kolu "
               f"{_f(pred['lever_mm'])} mm, katlanmış stop {_f(pred['folded_stop_deg'], 0)}°. Protokol: kitin README.md "
               "dosyası.")
    a, b = st.columns(2)
    if choice != "G":                                    # the generated kit's zip is offered by its own button above
        a.download_button("Ölçüm kitini indir (3MF + protokol, zip)", _kit_zip(str(kit), sums), f"{kit.name}.zip",
                          "application/zip", key="proto_fit_kit_zip")
    b.download_button("Ölçüm kaydı şablonunu indir (JSON)", tpl.encode("utf-8"), f"{kit.name}_record.json",
                      "application/json", key="proto_fit_template")
    text = st.text_area("Doldurulmuş ölçüm kaydı (JSON yapıştırın)", key="proto_fit_text", height=140)
    st.button("Kaydı doğrula ve tasarıma uygula", key="proto_fit_apply", disabled=not text.strip(),
              on_click=_apply_record, args=(pred,))      # a callback: the whole run below sees the new state
    if st.session_state.get(_FIT_ERROR):
        st.error("Ölçüm kaydı kullanılamadı (hiçbir şey uygulanmadı): " + st.session_state[_FIT_ERROR])
    held = st.session_state.get(_FIT)
    if held is not None and not design.validate(d):
        out = fit.apply(d, held["record"], held["pred"])
        st.dataframe([{"Büyüklük": r["quantity"], "Model": r["model"], "Ölçüm": r["measured"], "Birim": r["unit"],
                       "Not": r["note"]} for r in out["rows"]], hide_index=True, **figure_style.dataframe_width_kwargs())
        for w in out["warnings"]:
            st.warning(w)
        st.button("Ölçüm kaydını kaldır", key="proto_fit_clear", on_click=lambda: st.session_state.pop(_FIT, None))


def _make_kit(d):
    """Explicit action: the measurement kit of the editor's design (coupon, fit pairs, protocol, record template)."""
    name = f"fit_kit_{d.name}_{d.identity[:8]}"
    with st.spinner("Ölçüm kiti kuruluyor (kupon, üç uyum çifti, protokol)…"):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out = fit.export_kit(d, Path(tmp) / name)
                return {"identity": d.identity, "name": name, "zip": _zip_kit(Path(tmp) / name),
                        "pred": out["predictions"]}
        except Exception as exc:  # noqa: BLE001 - a failed kit is a visible result, never a stale success
            return {"identity": d.identity, "error": f"{type(exc).__name__}: {exc}"}


def _apply_record(pred):
    st.session_state.pop(_FIT, None)                     # fail closed: a failed paste never leaves an older record
    st.session_state.pop(_FIT_ERROR, None)
    try:
        st.session_state[_FIT] = {"record": fit.parse(st.session_state.get("proto_fit_text", ""), pred), "pred": pred}
    except fit.RecordError as exc:
        st.session_state[_FIT_ERROR] = str(exc)


def _with_record(d):
    """The design with an applied fit record (measured clearance and play); its identity changes with the record."""
    held = st.session_state.get(_FIT)
    if held is None:
        return d
    try:
        out = fit.apply(d, held["record"], held["pred"])
    except ValueError as exc:                      # e.g. a pin outside the hinge section: the editor shows the error
        st.error(f"Ölçüm kaydı bu tasarıma uygulanamadı: {exc}")
        return d
    c = out["design"].connection
    verdict = ("boşluklu açıklık kararı bu ölçümü k = 2 genişletilmiş belirsizlikle kullanır" if out["basis"] == "direct"
               else "aktarılmış ölçüm (başka tasarımın kiti): yalnız keşifte gösterilir, boşluklu açıklık kararı en kötü "
                    "durum modelinde kalır")
    st.info(f"Ölçüm kaydı uygulanıyor (kit {held['pred']['kit_design_name']} {held['pred']['kit_design_sha256'][:8]}, "
            f"özet {out['record_sha256'][:12]}, "
            f"{'doğrudan' if out['basis'] == 'direct' else 'aktarılmış'}): delik boşluğu {_f(c.hole_clearance_mm)} mm, "
            f"eksenel boşluk {_f(c.measured_axial_play_mm)} ± {_f(c.measured_axial_play_u_mm, 3)} mm, eğilme "
            f"{_f(c.measured_tilt_deg)} ± {_f(c.measured_tilt_u_deg, 3)}° (standart belirsizlik); {verdict}.")
    return out["design"]


# ------------------------------------------------------------------------------------- printed-pin demonstrator
@st.cache_data(show_spinner=False, max_entries=2)
def _folder_zip(folder: str, sums: str) -> bytes:
    """Every file of a committed package under its folder name; ``sums`` keys the cache to the content."""
    base = Path(folder)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(base.rglob("*")):
            if f.is_file():
                z.write(f, f"{base.name}/{f.relative_to(base).as_posix()}")
    return buf.getvalue()


def _pp_build(d, kit, pin_mm=None):
    """Explicit action: the demonstrator solids, their checks and the fold playback (≈ 30 s), keyed by package.
    ``pin_mm``: the pin variant posed in the assembly (default: the largest)."""
    with st.spinner("Gösterici katıları kuruluyor, katlanma taranıyor…"):
        try:
            demo = printed_pin.build(d, shown_pin_mm=pin_mm)
            chk = printed_pin.check(demo)
            return {"identity": kit, "figure": assembly_figure(demo["parts"], chk["sweep"]), "fold": chk["fold"],
                    "pin_mm": pin_mm}
        except Exception as exc:  # noqa: BLE001 - a failed build is a visible result, never a stale success
            return {"identity": kit, "error": f"{type(exc).__name__}: {exc}"}


def _pp_apply(pred, d):
    st.session_state.pop(_PP, None)                      # fail closed: a failed paste never leaves an older record
    st.session_state.pop(_PP_ERROR, None)
    try:
        text = st.session_state.get("proto_pp_text", "")
        st.session_state[_PP] = {**printed_pin.classify(printed_pin.parse(text, pred), pred, d), "text": text,
                                 "kit": pred["kit_design_sha256"]}
    except fit.RecordError as exc:
        st.session_state[_PP_ERROR] = str(exc)


def _owner_report(root):
    """The owner's report on a printed kit: what was said, not a trial record (nothing measured). None when the file
    is absent or malformed, so nothing is shown as confirmed."""
    try:
        r = json.loads((Path(root) / FIRST_PRINT).read_text(encoding="utf-8"))
        ok = (r["schema"] == OWNER_REPORT and len(r["kit_design_sha256"]) == 64
              and all(isinstance(r[k], str) and r[k] for k in ("reported", "kit_design_name"))
              and all(v in PIN_STATUS for v in r["pins"].values())
              and r["pins"][f"{float(r['confirmed_pin_mm']):.2f}"] == "works")
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return r if ok else None


def _print_observation(root):
    """A reported print of a kit's parts: seen and said, nothing measured. None when the file is absent or malformed,
    or when it carries a measurement, a process value or a qualification: those arrive through the kit's trial record,
    never through this note."""
    try:
        r = json.loads((Path(root) / CT4_PRINT).read_text(encoding="utf-8"))
        ok = (r["schema"] == PRINT_OBSERVATION and r["physical_qualification"] is False
              and all(len(r[k]) == 64 for k in ("joint_sha256", "kit_design_sha256"))
              and all(isinstance(r[k], str) and r[k] for k in ("reported", "state", "kit_confirmation", "instance"))
              and all(v is None for v in (*r["measurements"].values(), *r["process"].values()))
              and "not a brim" in r["terms"]["supports"])
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return r if ok else None


def _printed_pin(root: Path):
    st.subheader("Basılı pim gösterici (geçici, elle deneme)")
    st.caption("Metal pim alınmadan önce elle montaj ve katlanma denemesi: başlı PLA pim (dik, kafa tablada), distal lug "
               "üstündeki kanala yandan takılan düz PLA klips, metal kitin deliğiyle aynı kısa F1S mafsalı. Bu gösterici "
               "metal referansın yerine geçmez: gözlemleri **basılı pim gözlemi** olarak gösterilir, tasarıma "
               "uygulanmaz ve metal pimin boşluk, sürtünme, dayanım, temas yükü veya devir kanıtı değildir. Onaylı motorlu "
               "çalışma zarfı yoktur. Fiziksel yeterlilik: yok.")
    # a parse error belongs to the kit it was raised on
    base = Path(root) / PRINTED_PIN_KITS[st.radio("Gösterici kiti", list(PRINTED_PIN_KITS), key="proto_pp_kit",
                                                  horizontal=True,
                                                  on_change=lambda: st.session_state.pop(_PP_ERROR, None))]
    try:
        pred = json.loads((base / "predictions.json").read_text(encoding="utf-8"))
        tpl = (base / "deneme_kaydi.json").read_text(encoding="utf-8")
        sums = (base / "SHA256SUMS").read_text(encoding="utf-8")
        d = design.from_json((base / "design.json").read_text(encoding="utf-8"))
        g, f, kit = pred["geometry"], pred["fold"], pred["kit_design_sha256"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        st.info(f"Basılı pim gösterici paketi bulunamadı veya eksik ({type(exc).__name__}).")
        return
    st.caption(f"Paket {pred['kit_design_sha256'][:12]} (tasarım {pred['kit_design_name']} {pred['design_sha256'][:12]}). "
               + ("Baskı planı: yalnız `3mf/01B_mafsal_cifti.3mf` (mafsal çifti); pim ve klips ilk baskıdan kullanılır."
                  if d.connection.stop_tie else "İlk baskı: `3mf/01A_kucuk_parcalar.3mf` ve `3mf/01B_mafsal_cifti.3mf`."))
    # the owner's report belongs to the kit that was printed; another kit only takes its pin choice as a start
    report, pin = _owner_report(root), None
    if report is not None and f"{float(report['confirmed_pin_mm']):.2f}" in g["diametral_clearance_cad_mm"]:
        pin = f"{float(report['confirmed_pin_mm']):.2f}"
        states = " · ".join(f"Ø{_f(float(k))}: {PIN_STATUS[v]}" for k, v in sorted(report["pins"].items()))
        if report["kit_design_sha256"] == kit:
            st.info(f"**Bu kitin ilk baskısı ({report['reported']}; sahip bildirimi, ölçüm ve deneme kaydı yok):** "
                    f"{states}.")
        else:
            st.info(f"**Bu kit için fiziksel gözlem yok** (basılmadı). Pim seçimi önceki kitin "
                    f"({report['kit_design_name']}, {report['kit_design_sha256'][:12]}) ilk baskı bildiriminden gelir "
                    f"({report['reported']}; sahip bildirimi, ölçüm yok): {states}. O kitin gözlemleri bu kite "
                    "aktarılmaz; delik ve pimler aynı olduğu için yalnız başlangıç yapılandırmasını belirler.")
    rock, rock_clip = f.get("tightest_gap_with_rocking_mm"), f.get("tightest_gap_with_rocking_clip_bearing_mm") or {}
    gap = f.get("min_gap_mm")
    if gap is None:
        nominal_text = "bu konumda parçalar üst üste gelmiyor (açıklık tanımsız)"
    else:
        nominal_text = f"{_f(gap)} mm → " + ("temas yok" if gap > 0 else "TEMAS")       # a zero gap is contact
    if not rock:
        rocking_text = "hesaplanmadı"
    else:
        keys = [pin] if pin in rock else sorted(rock)

        def span(values):
            return _f(min(values)) + ("" if len(values) == 1 else f"…{_f(max(values))}")
        worst = [rock[k] for k in keys]
        clip = [rock_clip[k] for k in keys if k in rock_clip]
        rocking_text = ((f"Ø{_f(float(pin))} pim: " if pin in rock else "pim çeşidine göre ")
                        + f"{span(worst)} mm (ihtiyatlı sınır)"
                        + (f" / {span(clip)} mm (klips dayanmalı)" if len(clip) == len(keys) else "") + " → "
                        + ("temas beklenir" if min(worst + clip) <= 0 else "temas beklenmez")
                        + "; geometrik beklenti, açıklık kabulü değil")
    st.dataframe([{"Bileşen": f"Basılı pim Ø{_f(p)} ({k + 1} çentik)", "Değer": f"boy {_f(g['pin_length_mm'])} mm, "
                   f"CAD çap boşluğu {_f(g['diametral_clearance_cad_mm'][f'{p:.2f}'])} mm, kanal derinliği "
                   f"{_f(g['groove_depth_mm'][f'{p:.2f}'])} mm"} for k, p in enumerate(pred["pin_diameters_mm"])]
                 + ([{"Bileşen": f"Başlangıç yapılandırması: Ø{_f(float(pin))} pim "
                                 f"({pred['pin_diameters_mm'].index(float(pin)) + 1} çentik)",
                      "Değer": f"CAD çap boşluğu {_f(g['diametral_clearance_cad_mm'][pin])} mm; sallanma sınırı "
                               f"{_f(g['rocking']['worst_deg'][pin], 1)}° (ihtiyatlı) / "
                               f"{_f(g['rocking']['worst_clip_bearing_deg'][pin], 1)}° (klips dayanmalı); basılı pim ve "
                               "delik çapı ölçülmedi"}] if pin else [])
                 + [{"Bileşen": "Klips (düz PLA)", "Değer": f"{_f(g['clip_thickness_mm'], 1)} mm; ağız {_f(g['clip_mouth_mm'])} < "
                     f"kanal dibi Ø{_f(g['groove_root_mm'], 1)} mm (yaylanarak oturur)"},
                    {"Bileşen": "Mafsal deliği (metal tasarım)", "Değer": f"Ø{_f(g['hole_diameter_mm'])} mm, değiştirilmedi"},
                    {"Bileşen": "Lug yığını (katılardan)", "Değer": f"{_f(g['stack_mm'])} mm; kanal {_f(g['groove_start_above_stack_mm'])} mm "
                     f"üstünde; kafa altı → kanal yakın / uzak kenarı {_f(g['grip_near_flank_mm'])} / "
                     f"{_f(g['grip_far_flank_mm'])} mm; pul yok"},
                    {"Bileşen": "Eksenel hareket (açık montaj)", "Değer": f"uçtan uca {_f(g['end_play_total_mm'])} mm = "
                     f"nominal lug arası {_f(g['inter_lug_gap_mm'])} (aşağı) + tek taraflı klips tarafı payı "
                     f"{_f(g['clip_side_allowance_mm'])} mm (yukarı); sallanma ≤ {_f(min(g['rocking']['worst_deg'].values()), 1)}–"
                     f"{_f(max(g['rocking']['worst_deg'].values()), 1)}°"},
                    {"Bileşen": "Katlanma: nominal (sallanma yok)", "Değer": f"yararlı {_f(f['useful_travel_deg'], 0)}°; "
                     f"en dar konum {_f(f['tightest_angle_deg'], 0)}°: {nominal_text}; "
                     f"burun {_f(f['folded_stop_deg'], 0)}°"},
                    {"Bileşen": "Katlanma: tam sallanmada (geometrik beklenti)", "Değer": rocking_text},
                    {"Bileşen": "Çakışma / erişim", "Değer": ("açık, en dar ve katlı konumda çakışma yok" if all(
                        v < 1e-3 for v in pred["interference_mm3"].values()) else "ÇAKIŞMA VAR") + "; pim ve klips yolları "
                     + ("açık" if pred["access"]["pin_path_clear"] and pred["access"]["clip_path_clear"] else "KAPALI")}],
                 hide_index=True, **figure_style.dataframe_width_kwargs())
    with st.expander("Görseller: patlatılmış montaj, pim kesiti, açık / en dar / katlı"):
        for name, cap in (("patlatilmis_montaj.png", "Patlatılmış montaj"), ("pim_kesiti.png", "Pim ekseninden kesit"),
                          ("katlanma_konumlari.png", "Açık, en dar ara ve katlı konum")):
            if (base / "gorseller" / name).is_file():
                st.image(str(base / "gorseller" / name), caption=cap)
    a, b = st.columns(2)
    a.download_button("Gösterici paketini indir (zip)", _folder_zip(str(base), sums), f"{base.name}.zip",
                      "application/zip", key="proto_pp_zip")
    b.download_button("Deneme kaydı şablonunu indir (JSON)", tpl.encode("utf-8"), "deneme_kaydi.json",
                      "application/json", key="proto_pp_template")
    if st.button("Gösterici geometrisini kur ve katlanmayı oynat (≈ 30 s)", key="proto_pp_build"):
        st.session_state[_PP_BUILD] = _pp_build(d, kit, float(pin) if pin else None)
    built = st.session_state.get(_PP_BUILD)
    if built is not None:
        if built["identity"] != kit:
            st.warning("Paket değişti: kurulan gösterici güncel değil; yeniden kurun.")
        elif "error" in built:
            st.error("Gösterici kurulamadı: " + built["error"])
        else:
            rui._plot(built["figure"], "proto_pp_figure")
            if built.get("pin_mm"):
                st.caption(f"Gösterilen pim: Ø{_f(built['pin_mm'])} (ilk baskı bildiriminde çalışan çeşit). Oynatım nominal "
                           "geometridir; sallanma altındaki temas beklentisi tabloda ayrı satırdadır.")
    text = st.text_area("Doldurulmuş deneme kaydı (basılı pim gözlemi, JSON)", key="proto_pp_text", height=120)
    st.button("Gözlemi doğrula ve göster (tasarıma uygulanmaz)", key="proto_pp_apply", disabled=not text.strip(),
              on_click=_pp_apply, args=(pred, d))
    if st.session_state.get(_PP_ERROR):
        st.error("Deneme kaydı kullanılamadı (hiçbir şey gösterilmedi): " + st.session_state[_PP_ERROR])
    out = st.session_state.get(_PP)
    if out is not None and out["kit"] != kit:
        st.warning("Doğrulanmış gözlem başka bir kite ait ve gizlendi: gözlemler kitler arasında aktarılmaz.")
    elif out is not None and out["text"] != text:
        st.warning("Kayıt metni değişti: gösterilen gözlem bu metne ait değil ve gizlendi; yeniden doğrulayın.")
    elif out is not None:
        st.info(f"**{out['label']}** · kayıt {out['record_sha256'][:12]} · metal pim için doğrudan kanıt: hayır. "
                + " ".join(f"{r[0].upper()}{r[1:]}." for r in out["reasons"]))
        st.dataframe(out["rows"], hide_index=True, **figure_style.dataframe_width_kwargs())
        for w in out["warnings"]:
            st.warning(w)
        st.button("Deneme kaydını kaldır", key="proto_pp_clear", on_click=lambda: st.session_state.pop(_PP, None))


# ------------------------------------------------------------------------------------------ clevis/tongue joint
def _json(path):
    """A JSON file of the repository, or None when it is absent or unreadable (nothing is shown as a result)."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def clevis_figure(kit, sw):
    """Open assembly of the specimen and a client-side fold playback about the (tilted) pin axis."""
    sp, s = kit["specimen"], kit["specimen"]["spec"]
    fr = sp["meta"]["frame"]
    P, n = np.asarray(fr["P"]), np.asarray(fr["n"])
    limit = float(sw["clear_to_deg"])
    angles = [float(a) for a in np.arange(0.0, limit, FOLD_STEP_DEG)] + [limit]
    vo, fo = _mesh(sp["outer"])
    static = [(_mesh(sp["inner"]), PROXIMAL, "Çatal (iç kanat)"), (_mesh(kit["posed"]["pin"]), HARDWARE, "Pim"),
              (_mesh(kit["posed"]["clip"]), HARDWARE, "Klips")]

    def turned(a):                                           # Rodrigues, about n through P
        th = math.radians(s.fold * a)
        r = vo - P
        return P + r * math.cos(th) + np.cross(n, r) * math.sin(th) + np.outer(r @ n, n) * (1.0 - math.cos(th))

    def outer(a):
        return _mesh_trace(turned(a), fo, DISTAL, "Dil (dış kanat)")
    pts = np.vstack([m[0] for m, _, _ in static] + [turned(a) for a in angles])
    lo, hi = pts.min(axis=0) - 2.0, pts.max(axis=0) + 2.0
    box = (hi - lo) / (hi - lo).max()
    title = lambda a: f"θ = {s.fold * a:+.0f}° · " + ("açık konum (stop)" if a == 0 else "serbest sınır" if a == limit else "katlanıyor")  # noqa: E731
    frames = [go.Frame(data=[outer(a)], traces=[0], name=str(k), layout=dict(title_text=title(a))) for k, a in enumerate(angles)]
    still = dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))
    play = dict(mode="immediate", frame=dict(duration=400, redraw=True), transition=dict(duration=0), fromcurrent=True)
    fig = go.Figure(data=[outer(0.0)] + [_mesh_trace(*m, c, name) for m, c, name in static], frames=frames)
    fig.update_layout(
        height=620, title_text=title(0.0), margin=dict(l=0, r=0, t=40, b=90), legend=dict(x=0, y=1, xanchor="left", yanchor="top"),
        scene=dict(aspectmode="manual", aspectratio=dict(x=float(box[0]), y=float(box[1]), z=float(box[2])),
                   camera=dict(eye=dict(x=0.9, y=-0.75, z=0.9)),
                   xaxis=dict(title="x [mm] (veter)", range=[float(lo[0]), float(hi[0])], autorange=False),
                   yaxis=dict(title="y [mm] (açıklık)", range=[float(lo[1]), float(hi[1])], autorange=False),
                   zaxis=dict(title="z [mm] (mil)", range=[float(lo[2]), float(hi[2])], autorange=False, nticks=4)),
        updatemenus=[dict(type="buttons", showactive=False, direction="left", x=0, y=0, xanchor="left", yanchor="top",
                          buttons=[dict(label="▶", method="animate", args=[None, play]),
                                   dict(label="❚❚", method="animate", args=[[None], still])])],
        sliders=[dict(x=0.12, len=0.88, y=0, yanchor="top", currentvalue=dict(prefix="θ = ", suffix="°"),
                      steps=[dict(method="animate", label=f"{s.fold * a:+.0f}", args=[[f.name], still]) for f, a in zip(frames, angles)])])
    return fig


def _cl_build(d, spec, kit_id, protocol=None):
    """Explicit action: the specimen solids, the fold sweep on the solids and the playback (a few minutes)."""
    with st.spinner("Çatal–dil numunesi kuruluyor, katlanma katı modelde taranıyor…"):
        try:
            if clevis_kit.kit_identity(d, spec, protocol) != kit_id:
                raise ValueError("paket kimliği tasarım kaydıyla uyuşmuyor")
            kit = clevis_kit.build(d, spec)
            sw = clevis.sweep_to_contact(kit["specimen"], step_deg=5.0)
            return {"identity": kit_id, "figure": clevis_figure(kit, sw), "sweep": {k: v for k, v in sw.items() if k != "rows"},
                    "rows": sw["rows"]}
        except Exception as exc:  # noqa: BLE001 - a failed build is a visible result, never a stale success
            return {"identity": kit_id, "error": f"{type(exc).__name__}: {exc}"}


def _cl_apply(pred):
    st.session_state.pop(_CL, None)                       # fail closed: a failed paste never leaves an older record
    st.session_state.pop(_CL_ERROR, None)
    try:
        text = st.session_state.get("proto_cl_text", "")
        st.session_state[_CL] = {**clevis_kit.classify(clevis_kit.parse(text, pred), pred), "text": text,
                                 "kit": pred["kit_design_sha256"]}
    except fit.RecordError as exc:
        st.session_state[_CL_ERROR] = str(exc)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        st.session_state[_CL_ERROR] = f"kayıt veya paket verisi okunamadı ({type(exc).__name__}: {exc})"


def _status(label, ok, detail):
    return {"Hesap": label, "Durum": "tamam" if ok else "yok / bekliyor", "Ayrıntı": detail}


def _cl_guard(view):
    """A view whose data files are incomplete or malformed shows a warning instead of values or a traceback."""
    def run(root):
        try:
            view(root)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError, ArithmeticError) as exc:
            st.warning(f"Bu görünümün verisi eksik veya bozuk ({type(exc).__name__}: {exc}); kalan değerler gösterilmedi.")
    return run


def _cl_lowest(sel, with_fe: bool = True, scr: dict | None = None):
    """Lowest screening estimate of the selected joint at the reference case: the hand rows and either ``scr`` (the
    screening by material axis of the joint's own contact solutions) or (``with_fe``), when the study holds one for
    this joint, the peak of its first contact solution. (label, rpm), or None."""
    rows = [(r["label"], r["rpm_screening"]) for r in sel.get("strength_by_rpm", {}).get("6000", []) if r.get("rpm_screening")]
    if scr:
        rows.append((f"SE, {scr['criterion_label']} ({scr['label']})", scr["rpm_screening"]))
    elif with_fe and (sel.get("fe_screening") or {}).get("rpm_screening"):
        rows.append(("SE tepe gerilmesi (dil deliği)", sel["fe_screening"]["rpm_screening"]))
    return min(rows, key=lambda x: x[1]) if rows else None


def _cl_reference(sel):
    """The 6000 rpm reference row of the selected joint's loads (KeyError when the study does not hold it)."""
    row = next((r for r in sel["loads_by_rpm"] if r.get("rpm") == 6000.0), None)
    if row is None:
        raise KeyError("loads_by_rpm: 6000 dev/dk satırı yok")
    return row


def _cl_fe_runs(fe):
    """FE runs that count: converged, in force balance within 1 %, and with the fields the page shows."""
    need = ("contact_pressure_max_mpa", "h_hole_mm", "force_n", "tab_displacement_y_mm", "force_balance_error_n")
    return [r for r in (fe or {}).get("runs", []) if isinstance(r, dict) and "error" not in r and r.get("converged")
            and all(isinstance(r.get(k), (int, float)) for k in need) and r["force_n"] > 0
            and abs(r["force_balance_error_n"]) <= 0.01 * r["force_n"]]


def _cl_fe_failure(r):
    kind, detail = clevis_kit.fe_failure(r)
    return {"solver": "çözüm yok; MAPDL kaydı: " + detail[:80], "interrupted": "çözüm yok: MAPDL sonlandı, hata kaydı yok"
            }.get(kind, "çözüm yok: " + detail[:60])


def _cl_fe_cases(fe):
    """Rows of the load-case contact solutions (``fe_cases.json``): one per run, failed and unbalanced runs included
    and marked. A run counts only when it converged and its force and moment residuals are within 1 %."""
    rows, good = [], 0
    for name, r in ((fe or {}).get("runs") or {}).items():
        if not isinstance(r, dict):
            continue
        eq, pin, load = r.get("equilibrium") or {}, r.get("pin") or {}, r.get("load") or {}
        res = [eq.get("residual_force_ratio"), eq.get("residual_moment_ratio")]
        ok = clevis_kit.fe_run_ok(r)
        good += ok
        dem = clevis_kit.fe_run_demands(fe, name) if ok else None      # by material axis; None for a run of the first model
        peak = clevis_kit.fe_peak(r) if ok and dem is None else None
        gov = (dem or {}).get("governing")
        full = _cl_fe_full(fe, r) if dem else "—"
        force = load.get("force_n")
        rows.append({"Durum": name, "Pim": {"steel": "çelik", "pla": "PLA"}.get(pin.get("material"), str(pin.get("material", "?")))
                     + f" Ø{_f(pin.get('diameter_mm'))}",
                     "Kuvvet (x, y, z) [N]": "—" if not isinstance(force, list) else ", ".join(f"{x:g}" for x in force),
                     "Sonuç": "yakınsadı, dengede" if ok else (_cl_fe_failure(r) if r.get("error") else "SAYILMAZ (yakınsama/denge)"),
                     "Denge artığı (kuvvet / moment)": " / ".join("—" if not isinstance(x, (int, float)) else f"%{100.0 * abs(x):.2f}" for x in res),
                     "Tırnak yer değiştirmesi [mm]": _f(((r.get("tab") or {}).get("along_load_mm")), 3) if ok else "—",
                     "Malzeme": {"isotropic": "izotropik", "orthotropic": "ortotropik (duyarlılık)"}.get(r.get("material_model"), "?"),
                     "Katman düzleminde çekme [MPa]": "—" if not dem else _f(dem["in_plane_tension"]["mpa"], 1),
                     "Katmanlar arası çekme / basınç [MPa]": "—" if not dem else
                     f"{_f(dem['across_layer_tension']['mpa'], 1)} / {_f(dem['across_layer_compression']['mpa'], 1)}",
                     "Katmanlar arası kayma [MPa]": "—" if not dem else _f(dem["interlayer_shear"]["mpa"], 1),
                     "Basılı pim: katmanlar arası çekme [MPa]": "—" if not dem or "pin_across_layer_tension" not in dem
                     else _f(dem["pin_across_layer_tension"]["mpa"], 1),
                     "Yöneten ölçüt ve yeri": ("—" if not peak else f"asal gerilme {_f(peak['s1_mpa'], 1)} MPa · {peak['label']} (ilk model)")
                     if not gov else f"{clevis_kit.FE_CRITERIA[gov['criterion']]} · {gov['label']} · izin verilenin %{100.0 * gov['ratio_to_allowable']:.0f}'i",
                     FULL_COVERAGE: full})
    return good, rows


FULL_COVERAGE = "Tüm yapısal bölgelerde çekme (2026-12-05)"
SCREENING_CORRECTION = ("Düzeltme (2026-12-05): bu tarama değeri, yayımlanan kitlerin sabit bölge listesindendir; liste dil deliğinin pim "
                        "yatağındaki duvarını ve gövde bütünü bölgelerini dışarıda bırakır.")


def _cl_scr_note(fe, scr) -> str:
    """The dated correction beside a screening figure of the fixed zone list, with the governing run read over every zone."""
    run = ((fe or {}).get("runs") or {}).get((scr or {}).get("run"))
    return SCREENING_CORRECTION + ("" if not isinstance(run, dict) else f" Aynı durum (`{scr['run']}`) tüm yapısal bölgeler üzerinden: {_cl_fe_full(fe, run)}.")


def _cl_fe_full(fe, r) -> str:
    """The run's largest tensile ratio over every zone of its stress record (``rotor_fe.demands``): the earlier zone list
    leaves the tongue's hole wall and the whole-body zones out. Incomplete data reads as not assessed, never as a pass."""
    allow, cov = clevis_kit._fe_allowables(fe), rotor_fe.demands(r)
    if allow is None or not cov["assessed"]:
        return "değerlendirilmedi: " + ("beyan edilmiş değer yok" if allow is None else cov["why"])
    g = rotor_fe.utilisation(cov["criteria"], {"in_plane_mpa": allow[0], "interlayer_mpa": allow[1]}, 1.0)["governing"]
    return (f"{clevis_kit.FE_CRITERIA[g['criterion']]} · {g['zone']} · izin verilenin %{100.0 * g['ratio_to_allowable']:.0f}'i"
            + (" · delik kenarında temas tepesi, ağa bağlı" if g["contact_zone"] else ""))


def _cl_rotor(sel):
    """(ok, detail) of the full-rotor sweep and the fold limit with the joint's play, read from the study's data."""
    rot, play = sel.get("rotor_sweep"), sel.get("play_limit")
    if not rot or not play:
        return False, "—"
    limits = [c.get("clear_to_deg") for c in play.values()]
    if rot.get("failed_poses_deg") or not rot.get("clear") or any(v is None for v in limits):
        return False, "örtüşme veya çözülemeyen poz var: açık sayılmaz"
    return True, (f"göbek ve karşı iç kanat: örtüşme yok; boşluk alınmış durumda serbest katlanma en az {_f(min(limits), 2)}° "
                  f"({len(limits)} durum)")


def _cl_selected(root: Path, where: dict):
    base = Path(root) / where["kit"]
    try:
        pred = json.loads((base / "predictions.json").read_text(encoding="utf-8"))
        rec = json.loads((base / "spec.json").read_text(encoding="utf-8"))
        tpl = (base / "deneme_kaydi.json").read_text(encoding="utf-8")
        sums = (base / "SHA256SUMS").read_text(encoding="utf-8")
        d = design.from_json(json.dumps(rec["reference_design"]))
        spec = clevis.ClevisSpec(**rec["clevis"])
        g, f, kit, joint = pred["geometry"], pred["fold"], pred["kit_design_sha256"], pred["joint_sha256"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        st.info(f"Çatal–dil numune paketi bulunamadı veya eksik ({type(exc).__name__}).")
        return
    st.caption(f"Paket {kit[:12]} ({pred['kit_design_name']}; mafsal {joint[:12]}; referans kanat {pred['design_sha256'][:12]}). İlk baskı: "
               "`3mf/01A_kucuk_parcalar.3mf` ve `3mf/01B_catal_ve_dil.3mf`."
               + ("" if not pred.get("issued_kit") else f" Protokol sürümü {pred.get('protocol_revision')}: parçalar yayımlanan "
                  f"{pred['issued_kit']['kit_design_sha256'][:12]} paketiyle bayt bayt aynıdır (geometri değişmedi); yalnız protokol, "
                  "kayıt alanları ve model değerleri güncellendi."))
    obs = _print_observation(root)
    obs = obs if obs is not None and obs["joint_sha256"] == joint else None
    if obs is None:
        st.info("**Bu kit için fiziksel gözlem yok** (bildirilmiş bir baskı yok). F1S ve F1S-R1 kitlerinin gözlemleri bu kite "
                "aktarılmaz. Aşağıdaki her değer modeldir; devirler referans durumdur, izin verilen devir değildir.")
    else:
        st.info(f"**Bu parçaların bir baskısı bildirildi ({obs['reported']}, operatör videosu; nitel gözlem):** numune basıldı, monte "
                "edildi ve elle açılıp katlandı. Operatör, baskı altındaki desteklerin (parçaların altına basılan destek; kenar "
                "eteği değil) kolay söküldüğünü, yüzey kalitesinin özellikle iç bölgelerde kötü kaldığını bildirdi. **Ölçüm yok:** "
                "katlanma açısı, boyutlar, kuvvet–yer değiştirme, dayanım, yorulma ve devir verilmedi; parçaların eğik basıldığı söylendi, "
                "ancak baskı açısı, destek ayarları, takılan pim ve hangi paketten basıldığı bildirilmedi. Bu gözlem bir deneme kaydı değildir ve aşağıdaki model "
                "değerlerini doğrulamaz veya değiştirmez; devirler referans durumdur, izin verilen devir değildir. F1S ve F1S-R1 "
                "gözlemleri bu kite aktarılmaz. Fiziksel yeterlilik: yok.")
    study_js, fe = _json(Path(root) / where["study"]) or {}, _json(Path(root) / where["fe"])
    sel = study_js.get("selected") or {}
    # the study and the FE runs are shown only when they belong to this package's joint
    if sel and sel.get("identity") != joint:
        st.warning("Çalışma dosyası bu paketin mafsal kimliğine ait değil: çalışma değerleri gösterilmedi.")
        sel = {}
    if fe is not None and (fe.get("geometry") or {}).get("kit_sha256", fe.get("kit_sha256")) != joint:
        st.warning("Sonlu eleman sonuçları bu paketin mafsal kimliğine ait değil: gösterilmedi.")
        fe = None
    cases = isinstance((fe or {}).get("runs"), dict)          # the load-case format; the CT1 runs are a list
    steps = clevis_kit.fe_step_checks(fe, g["tab_lever_mm"], pred["test_plan"]["safety_factor"],
                                      flap_n=max(pred["test_plan"]["flap_steps_n"])) if cases else []   # this kit's own steps
    solved = sum(1 for c in steps if c.get("run") and not c.get("pins_missing_mm"))   # with every pin of the kit it is run with
    refused = clevis_kit.fe_refusals({"checks": steps})       # the page reads the live file: a step it no longer carries shows
    st.dataframe([
        {"Büyüklük": "Katlanma yönü", "Değer": f["direction"] + "; açık konum θ = 0, + ileri"},
        {"Büyüklük": "Serbest katlanma (katı model)", "Değer": f"{_f(f['clear_to_deg'], 1)}°; ilk temas "
         f"{_f(f['first_contact_deg'], 0)}°; yasa {_f(f['law_travel_deg'], 0)}°; adım {_f(f['step_deg'], 0)}°"},
        {"Büyüklük": "Açık stop", "Değer": ("geri yönde devreye giriyor" if f["stop_engages"] else "DEVREYE GİRMİYOR")
         + f"; açık konumda örtüşme {_f(f['open_overlap_mm3'], 3)} mm³; kol {_f(g['stop_lever_mm'], 1)} mm"},
        {"Büyüklük": "Çözülemeyen pozlar", "Değer": "yok" if not f["failed_poses_deg"] else
         "çözülemedi (açık sayılmaz): " + ", ".join(f"{a:g}°" for a in f["failed_poses_deg"])},
        {"Büyüklük": "Pim ekseni", "Değer": f"yerel veter düzlemine dik; mile göre {_f(g['axis_tilt_deg'], 1)}° eğik"},
        {"Büyüklük": "Katmanlar", "Değer": f"dil {_f(g['tongue_mm'], 1)} mm, yuva {_f(g['slot_width_mm'])} mm, yanaklar 2 × "
         f"{_f(g['cheek_mm'], 1)} mm, toplam {_f(g['knuckle_thickness_mm'], 1)} mm (kanat pimde "
         f"{_f(g['blade_thickness_at_pin_mm'])} mm)"},
        {"Büyüklük": "Delik / pimler", "Değer": f"üç delik Ø{_f(g['hole_diameter_mm'])} mm; basılı pim Ø"
         + " / ".join(_f(p) for p in pred["pin_diameters_mm"]) + f" mm, boy {_f(g['pin_length_mm'])} mm; klipsli"},
        {"Büyüklük": "Boşluk (yalnız geometriden)", "Değer": f"eksenel {_f(g['end_play_total_mm'])} mm; sallanma ±"
         f"{_f(g['rocking_deg'])}°; tırnakta {_f(g['rocking_at_tab_total_mm'])} mm"},
        {"Büyüklük": "Bindirme / duvar yarıçapı", "Değer": f"{_f(g['lap_radius_mm'], 1)} / {_f(g['wall_radius_mm'], 1)} mm; pim "
         f"hücum kenarına {_f(g['pin_to_leading_edge_mm'], 1)} mm, firar kenarına {_f(g['pin_to_trailing_edge_mm'], 1)} mm"},
        *_cl_extra_rows(pred, sel),
    ], hide_index=True, **figure_style.dataframe_width_kwargs())
    sf = pred["test_plan"]["safety_factor"]
    scr = clevis_kit.fe_directional_screening(fe, sf) if cases else None
    # a kit with load-case solutions is screened by material axis; the archived kit keeps its own first figure
    archived = not cases and bool(where.get("fe_cases"))
    low, fes = _cl_lowest(sel, with_fe=archived, scr=scr), sel.get("fe_screening") if archived else None
    if low:
        st.caption(f"En düşük tarama tahmini (6000 dev/dk referans durumu, emniyet katsayısı dahil): **{low[0]}**, "
                   f"{_f(low[1], 0)} dev/dk. Bu bir sınır veya izin değildir; keşif malzeme değerleriyle hesaptır."
                   + (f" SE: dil deliğinde en büyük asal gerilme {_f(fes['s1_at_reference_mpa'], 1)} MPa "
                      f"({_f(fes['reference_pin_force_n'], 0)} N pim kuvvetinde; çözüm {_f(fes['run_force_n'], 0)} N)." if fes else ""))
    if not cases and where.get("fe_cases"):                  # the archived kit's own figure, and its correction beside it
        later = clevis_kit.fe_directional_screening(_cl_fe_bound(root, where), sf)
        if later:
            st.caption(f"Düzeltme (2026-11-27): yukarıdaki SE değeri pimi delik çapında (boşluksuz) alan ilk modeldendir. Pimin gerçek "
                       f"boşluğu, yüz ve stop temasları ve her gövdenin kendi katman ekseniyle aynı mafsalın taraması: "
                       f"{later['criterion_label']} {_f(later['demand_mpa'], 1)} MPa, {later['label']} → {_f(later['rpm_screening'], 0)} dev/dk "
                       "(kayıt: ct4_test_readiness_20261127). Hiçbiri sınır değildir.")
    if scr:
        dm = scr["demands"]
        st.caption(f"Temas çözümlerinden tarama (kendi referans pim kuvveti {_f(scr['reference_pin_force_n'], 0)} N; kullanılan durumlar: "
                   + ", ".join(f"`{n}`" for n in scr["runs_used"]) + f"; yöneten `{scr['run']}`"
                   + ("" if not scr["runs_missing"] else "; **BİRLEŞİK REFERANS DURUMU ÇÖZÜLMEDİ: tarama yalnız çekmeden, eksik**") + "), "
                   f"katman yönüne göre: **{scr['criterion_label']} {_f(scr['demand_mpa'], 1)} MPa, {scr['label']}** → "
                   f"{_f(scr['rpm_screening'], 0)} dev/dk ({_f(scr['allowable_mpa'], 0)} MPa, emniyet katsayısı {_f(scr['safety_factor'], 0)}). "
                   f"Aynı durumda katman düzleminde çekme {_f(dm['in_plane_tension']['mpa'], 1)} MPa, katmanlar arası çekme "
                   f"{_f(dm['across_layer_tension']['mpa'], 1)} MPa, katmanlar arası basınç {_f(dm['across_layer_compression']['mpa'], 1)} MPa, "
                   f"katmanlar arası kayma {_f(dm['interlayer_shear']['mpa'], 1)} MPa (basınç ve kayma için beyan edilmiş değer yoktur: "
                   "yalnız büyüklük). Düğüm tepe değeridir, ağa bağlıdır; sınır veya izin değildir. " + _cl_scr_note(fe, scr))
    if sel.get("loads_by_rpm"):
        st.markdown("**Yük durumları (tam kanat, yalnız merkezkaç; referans durumlar, izin değil)**")
        st.dataframe([{"Devir [dev/dk]": f"{r['rpm']:.0f}", "Merkezkaç [N]": _f(r["cf_force_n"], 0),
                       "Stopa oturma momenti [N·mm]": _f(r["seating_moment_nmm"], 0),
                       "Oturuyor": "evet" if r["seated"] else "HAYIR", "Stop kuvveti [N]": _f(r["stop_force_n"], 1),
                       "Pim kuvveti [N]": _f(r["pin_force_inplane_n"], 0)} for r in sel["loads_by_rpm"]],
                     hide_index=True, **figure_style.dataframe_width_kwargs())
    fin = study_js.get("finalists") or {}
    runs = [] if cases else _cl_fe_runs(fe)               # a file with failed or partial runs must not break the page
    finest = min(runs, key=lambda r: r["h_hole_mm"]) if runs else None
    n_cases, case_rows = _cl_fe_cases(fe) if cases else (0, [])
    rotor_ok, rotor_detail = _cl_rotor(sel)
    mesh = (sel.get("fe_screening") or {}).get("mesh_change_fine_vs_coarse")
    st.markdown("**Hesap durumu**")
    st.dataframe([
        _status("Yasa taraması", bool(study_js.get("law_grid")), f"{study_js.get('law_grid', {}).get('candidates', 0)} aday; "
                f"tüm ölçütleri sağlayan {study_js.get('law_grid', {}).get('meeting_every_criterion', 0)}"),
        _status("Katı model çapraz kontrolü", bool(fin), ", ".join(f"{k}: {_f(v['sweep']['clear_to_deg'], 0)}°" if v.get("sweep") else f"{k}: başarısız"
                                                                     for k, v in fin.items()) or "—"),
        _status("Tam rotor taraması ve boşluklu katlanma sınırı", rotor_ok, rotor_detail),
        _status("Sonlu eleman / temas (ANSYS MAPDL)", bool(scr) and not scr["runs_missing"] and bool(steps) and solved == len(steps) and not refused,
                f"{n_cases} / {len(case_rows)} yük durumu yakınsadı ve dengede; referans yük durumu "
                + ("ÇÖZÜLMEDİ" if not scr else "çözüldü" if not scr["runs_missing"] else "yalnız çekme çözüldü (birleşik durum eksik)") + f"; protokolün en büyük adımlarından {solved} / {len(steps)} çözüldü"
                + ("" if not refused else "; SINIRI AŞAN ADIM: " + ", ".join(c["step"] for c in refused)) + "; tablo aşağıda") if cases else
        _status("Sonlu eleman / temas (ANSYS MAPDL)", bool(runs),
                (f"{len(runs)} yakınsamış çözüm; açıklık boyunca çekme; en ince ağda (delikte {_f(finest['h_hole_mm'])} mm, "
                 f"{_f(finest['force_n'], 0)} N) en büyük temas basıncı {_f(finest['contact_pressure_max_mpa'], 1)} MPa, "
                 f"tırnak uzaması {_f(finest['tab_displacement_y_mm'], 3)} mm; sıfır boşluklu pim, tepe değerleri ağa bağlıdır"
                 + ("" if mesh is None else f" (dil deliğindeki asal gerilme kaba → ince ağda %{100.0 * mesh:+.0f})")) if finest else "çözüm yok"),
        _status("Dilimleme", False, "dilimleyici kurulu değil; operatör önizlemesi bekleniyor"),
        _status("Fiziksel deneme", False, "bildirilmiş baskı yok" if obs is None else
                "bir kez basıldı ve elle katlandı (video, nitel); ölçüm ve deneme kaydı yok"),
    ], hide_index=True, **figure_style.dataframe_width_kwargs())
    if steps:
        st.markdown("**Protokolün en büyük adımları: her biri o denemede kullanılan pimle (model, izin değil)**")
        st.dataframe([{"Adım": c["step"], "Çözülen pimler [mm]": ", ".join(_f(x) for x in c["pins_solved_mm"]) or "çözülmedi",
                       "Çözülmeyen pimler [mm]": ", ".join(_f(x) for x in c["pins_missing_mm"]) or "—",
                       "Yöneten ölçüt ve yeri": "—" if not c.get("run") else f"{c['criterion_label']} · {c['label']}",
                       "Değer / beyan [MPa]": "—" if not c.get("run") else f"{_f(c['demand_mpa'], 1)} / {_f(c['allowable_mpa'], 0)}",
                       "Emniyet katsayılı oran": "—" if not c.get("run") else f"%{100.0 * c['utilisation_with_safety_factor']:.0f}",
                       "Tırnak yer değiştirmesi [mm]": "—" if not c.get("displacement_range_mm") else
                       " – ".join(_f(x, 2) for x in c["displacement_range_mm"])} for c in steps],
                     hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Metal pimli çözüm basılı pimli adımın yerine konmaz. Çözülmeyen pim veya adım için model bir şey söylemez; "
                   "bu, o adımda hasar olacağı anlamına gelmez. Protokolün her adımı paketin `DENEME_PROTOKOLU.md` dosyasındadır.")
    if case_rows:
        frames = (fe.get("geometry") or {}).get("print") or {}
        axis = {0: "u (veter)", 1: "v (açıklık)", 2: "w (pim ekseni)"}
        st.markdown("**Temas çözümleri (kısa numune, ANSYS MAPDL; keşif malzeme değerleri, izin değil)**")
        st.dataframe(case_rows, hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Düzeltme (2026-12-05): «Yöneten ölçüt ve yeri» sütunu, yayımlanan kitlerin kullandığı sabit bölge listesindendir; bu liste dil "
                   "deliğinin pim yatağındaki duvarını ve gövde bütünü bölgelerini dışarıda bırakır. Son sütun aynı çözümü bütün yapısal bölgeler "
                   "üzerinden okur (çelik pim ve yük uygulama bölgesi hariç; basılı pim kendi ölçütüyle dahildir). Delik kenarındaki tepeler temas tepesidir ve ağa bağlıdır: ne hasar "
                   "tahmini ne de pay verir. Yayımlanan kitlerin dosyaları ve yük adımları değiştirilmedi.")
        st.caption("Sayılmayan veya çözülemeyen durumlar tabloda kalır. Pimin gerçek boşluğu ve basılı pim ayrı durumlardır. "
                   + ("Katman yığılma ekseni her gövde için baskı dönüşümünden alınır: "
                      + "; ".join(f"{n} {axis.get(frames[k].get('axis'), '?')}" for k, n in (("clevis", "çatal"), ("tongue", "dil"), ("pin", "pim"))
                                  if isinstance(frames.get(k), dict)) + ". " if frames else "")
                   + "Gerilmeler katman düzlemindeki ve katmanlar arası bileşenlere ayrılır; ortotropik malzeme yalnız duyarlılıktır. "
                   "Ölçülmüş malzeme verisi yoktur.")
    with st.expander("Görseller: montaj, patlatılmış montaj, kesit ve katlanma (CAD önizleme)"):
        for name, cap in (("montaj_acik.png", "Montajlı, açık konum"), ("patlatilmis_montaj.png", "Patlatılmış montaj"),
                          ("kesit_ve_katlanma.png", "Pim kesiti ve katlanma konumları"),
                          ("onizleme_01B_catal_ve_dil.png", "Plaka 01B (CAD önizleme, dilimleyici önizlemesi değil)")):
            if (base / "gorseller" / name).is_file():
                st.image(str(base / "gorseller" / name), caption=cap)
    a, b = st.columns(2)
    a.download_button("Numune paketini indir (zip)", _folder_zip(str(base), sums), f"{base.name}.zip", "application/zip",
                      key="proto_cl_zip")
    b.download_button("Deneme kaydı şablonunu indir (JSON)", tpl.encode("utf-8"), "deneme_kaydi.json", "application/json",
                      key="proto_cl_template")
    if st.button("Numuneyi kur, katlanmayı katı modelde tara ve oynat (" + ("≈ 5–10 dk" if (pred.get("surface") or {}).get("skin") == "blended"
                                                                               else "≈ 3–5 dk") + ")", key="proto_cl_build"):
        st.session_state[_CL_BUILD] = _cl_build(d, spec, kit, pred.get("protocol_revision"))
    built = st.session_state.get(_CL_BUILD)
    if built is not None:
        if built["identity"] != kit:
            st.warning("Paket değişti: kurulan numune güncel değil; yeniden kurun.")
        elif "error" in built:
            st.error("Numune kurulamadı veya taranamadı: " + built["error"])
        else:
            sw = built["sweep"]
            rui._plot(built["figure"], "proto_cl_figure")
            st.caption(f"Bu oturumda taranan: serbest {_f(sw['clear_to_deg'], 1)}°, ilk temas "
                       + ("yok" if sw["first_contact_deg"] is None else f"{_f(sw['first_contact_deg'], 0)}°")
                       + f"; açık konumda örtüşme {_f(sw['open_overlap_mm3'], 3)} mm³; stop "
                       + ("devrede" if sw["stop_engages"] else "DEVREDE DEĞİL")
                       + ("" if not sw["failed_poses_deg"] else "; çözülemeyen pozlar: " + ", ".join(f"{a:g}°" for a in sw["failed_poses_deg"])))
    text = st.text_area("Doldurulmuş deneme kaydı (çatal–dil numunesi, JSON)", key="proto_cl_text", height=120)
    st.button("Gözlemi doğrula ve göster (tasarıma uygulanmaz)", key="proto_cl_apply", disabled=not text.strip(),
              on_click=_cl_apply, args=(pred,))
    if st.session_state.get(_CL_ERROR):
        st.error("Deneme kaydı kullanılamadı (hiçbir şey gösterilmedi): " + st.session_state[_CL_ERROR])
    out = st.session_state.get(_CL)
    if out is not None and out["kit"] != kit:
        st.warning("Doğrulanmış gözlem başka bir kite ait ve gizlendi.")
    elif out is not None and out["text"] != text:
        st.warning("Kayıt metni değişti: gösterilen gözlem bu metne ait değil ve gizlendi; yeniden doğrulayın.")
    elif out is not None:
        st.info(f"**{out['label']}** · kayıt {out['record_sha256'][:12]} · metal pim veya devir için kanıt: hayır.")
        st.dataframe(out["rows"], hide_index=True, **figure_style.dataframe_width_kwargs())
        if out.get("trials"):
            st.markdown("**Yük denemeleri (her biri kendi pimiyle değerlendirilir; sınırı aşan gözlem silinmez)**")
            st.dataframe(out["trials"], hide_index=True, **figure_style.dataframe_width_kwargs())
        for w in out["warnings"]:
            st.warning(w)


def _cl_extra_rows(pred, sel):
    """Rows that exist only when the package or its study holds them: surface, seating against pin friction, the
    fold limit with combined play, the path check, and the specimen's limit kept apart from the rotor's."""
    rows, s = [], pred.get("surface") or {}
    if s.get("skin") == "blended":
        rows.append({"Büyüklük": "Açık yüzey", "Değer": f"taşan plaka yok; kesit yumuşakça kalınlaştırılmış: her yüzde en çok "
                     f"{_f(s['smooth_deviation_mm'], 1)} mm sapma, kalınlık oranı en çok %{100.0 * s['max_thickness_ratio']:.0f}, "
                     f"açıklık boyunca {_f(s['affected_span_mm'], 0)} mm; değiştirilmemiş profil değildir"})
    elif s:
        rows.append({"Büyüklük": "Açık yüzey", "Değer": f"düz plakalar ve kök bloğu her yüzden {_f(s['abrupt_step_mm'])} mm taşar (ani basamak)"})
    seat = sel.get("seating")
    if seat:
        rows.append({"Büyüklük": "Oturma kolu / pim sürtünmesi", "Değer": f"e = M/P = {_f(seat['lever_mm'])} mm; sürtünme kolu μ·r'ye oranı: "
                     + ", ".join(f"μ {k}: {_f(v, 1)}" for k, v in seat["ratio_to_friction"].items())
                     + " (1'in altında merkezkaç tek başına stopa oturtmaya yetmeyebilir; μ ölçülmedi)"})
    summ = sel.get("play_limit_summary")
    if summ:
        rows.append({"Büyüklük": "Tam rotor katlanması", "Değer": f"nominal {_f(sel['sweep']['clear_to_deg'], 2)}°; birlikte olabilen boşluk "
                     f"pozlarında en az {_f(summ['lowest_deg'], 2)}° ({summ['poses']} poz; örnekleme, genel en kötü durumun kanıtı değil)"
                     + ("" if not summ["unresolved_or_blocked"] else "; ÇÖZÜLEMEYEN/KAPALI: " + ", ".join(summ["unresolved_or_blocked"]))})
    path = sel.get("path_check")
    if path:
        rows.append({"Büyüklük": "Katlanma yolu (dil, kuyruk, pim ve klips dahil)", "Değer": "engelleyen temas yok" if not path["blocked"] else
                     "ENGEL: " + "; ".join(f"{k} @ {', '.join(f'{a:g}°' for a in v)}" for k, v in path["blocked"].items())})
    if sel.get("specimen_sweep"):
        rows.append({"Büyüklük": "Numune ile rotor ayrımı", "Değer": f"kısa numune {_f(sel['specimen_sweep']['clear_to_deg'], 1)}°'ye, tam rotor "
                     f"{_f(sel['sweep']['clear_to_deg'], 2)}°'ye kadar serbest: numunenin katlanması rotoru doğrulamaz"})
    return rows


def _cl_engineer(root: Path):
    r = _json(Path(root) / ENGINEER / "alternative_clevis.json")
    if r is None:
        st.info("Mühendisin konseptinin değerlendirmesi bulunamadı.")
        return
    f, o, g = r["fold"], r["outer"], r["geometry"]
    st.caption(f"Kaynak: `{r['source']['file']}`, SHA-256 {str(r['source']['sha256'])[:12]}… (bağımsız mühendisin dosyası; depoda yok). "
               "Katılar dosyadan yeniden kuruldu; kit, indirme ve fiziksel gözlem yoktur.")
    st.dataframe([
        {"Büyüklük": "Geri katlanma", "Değer": f"{abs(f['backward_first_overlap_deg']):g}°'de örtüşme: alın stopu geri yönü kapatıyor"},
        {"Büyüklük": "İleri katlanma", "Değer": f"{_f(f['forward_clear_to_deg'], 0)}°'ye kadar serbest; dosyadaki 86° pozu "
         f"{_f(f['overlap_at_86_deg_mm3'], 1)} mm³ örtüşüyor; göbek {f['hub_first_overlap_deg']:g}°'den sonra"},
        {"Büyüklük": "Merkezkaç momenti (6000 dev/dk)", "Değer": f"{_f(o['cf_moment_about_pin_nmm'], 0)} N·mm, stoptan ayıran yönde; "
         f"denge açık konumun {_f(o['cf_equilibrium_fold_deg'], 1)}° ilerisinde"},
        {"Büyüklük": "Delikler", "Değer": f"dil Ø{_f(g['tongue_hole_mm'], 0)}, yanaklar Ø{_f(g['cheek_hole_mm'], 0)} mm; pim ve "
         "tutucu modellenmemiş"},
        {"Büyüklük": "Kalınlıklar", "Değer": f"dil {_f(g['tongue_thickness_mm'], 1)} mm; yanaklar toplam "
         f"{_f(g['cheek_thickness_total_mm'])} mm; yuva {_f(g['slot_mm'], 1)} mm"},
        {"Büyüklük": "Yeniden kurulum denetimi", "Değer": "dosyanın B-rep köşeleri yeniden kurulan yüzeylere ≤ "
         f"{_f(max(v['max_distance_to_rebuilt_surface_mm'] for v in r['rebuild_check'].values()), 3)} mm"
         + (f"; Fusion görüntü ağının {r['display_mesh_check']['points']} yüzey noktası ≤ "
            f"{_f(r['display_mesh_check']['max_distance_mm'], 3)} mm" if r.get("display_mesh_check") else "")},
    ], hide_index=True, **figure_style.dataframe_width_kwargs())
    for name, cap in (("alternative_fold.png", "Üstten görünüş ve katlanma taraması (yeniden kurulan katılar)"),
                      ("alternative_pin_section.png", "Pim ekseninden kesit")):
        if (Path(root) / ENGINEER / name).is_file():
            st.image(str(Path(root) / ENGINEER / name), caption=cap)


def _cl_bound(root: Path, where: dict):
    """A kit's study block, only when it belongs to the kit's joint (else None)."""
    pred = _json(Path(root) / where["kit"] / "predictions.json") or {}
    sel = (_json(Path(root) / where["study"]) or {}).get("selected")
    return sel if sel and pred.get("joint_sha256") and sel.get("identity") == pred["joint_sha256"] else None


def _cl_fe_bound(root: Path, where: dict):
    """A kit's load-case contact solutions, only when they belong to the kit's joint (else None)."""
    pred = _json(Path(root) / where["kit"] / "predictions.json") or {}
    fe = _json(Path(root) / where.get("fe_cases", where["fe"]))
    return fe if fe and pred.get("joint_sha256") and (fe.get("geometry") or {}).get("kit_sha256") == pred["joint_sha256"] else None


def _cl_column(sel, fe=None):
    """One joint's column of the comparison, from its own study and its own contact solutions."""
    scr = clevis_kit.fe_directional_screening(fe)
    ref, low, r = _cl_reference(sel), _cl_lowest(sel, with_fe=False), 0.5 * sel["spec"]["pin_diameter_mm"]
    rows = {x["key"]: x["stress_mpa"] for x in sel["strength_by_rpm"]["6000"]}
    lever = ref["seating_moment_nmm"] / ref["pin_force_inplane_n"]
    surf = sel.get("surface") or {}
    step = 0.5 * (sel["spec"]["thickness_mm"] - sel["frame"]["blade_thickness_at_pin_mm"] * math.cos(math.radians(sel["frame"]["tilt_deg"])))
    play = (sel.get("play_limit_summary") or {}).get("lowest_deg")
    return {"Kanıt": "CAD, elle hesap, temas SE; baskı bildirilmedi",
            "Katlanma (tam rotor, katı tarama)": f"ileri {_f(sel['sweep']['clear_to_deg'], 2)}°" + ("" if play is None else f"; boşlukla en az {_f(play, 2)}°"),
            "Açık yüzey": (f"ani basamak yok; yumuşak kalınlaşma ±{_f(surf['smooth_deviation_mm'], 1)} mm, kalınlık oranı %{100.0 * surf['max_thickness_ratio']:.0f}"
                           if surf.get("skin") == "blended" else f"plakalar her yüzden {_f(step)} mm taşar (ani basamak)"),
            "Dış parça kütlesi / merkezkaç": f"{_f(ref['outer_mass_g'])} g / {_f(ref['cf_force_n'], 0)} N",
            "Merkezkaç stopa oturtuyor mu": f"evet ({_f(ref['seating_moment_nmm'], 0)} N·mm, stop {_f(ref['stop_force_n'], 1)} N)",
            "Oturma kolu e = M/P (μ = 0,3 sürtünme koluna oranı)": f"{_f(lever)} mm ({_f(lever / (0.3 * r), 1)})",
            "Pim eğilmesi / dil yatak basıncı": f"{_f(rows.get('pin_bending'), 1)} / {_f(rows.get('bearing_tongue'), 1)} MPa",
            "En düşük elle tarama satırı": "—" if not low else f"{low[0]}: {_f(low[1], 0)} dev/dk",
            "Temas SE taraması (aynı model, kendi referans yükü)": "çözüm yok" if not scr else
            f"{scr['criterion_label']}, {scr['label']}: {_f(scr['demand_mpa'], 1)} / {_f(scr['allowable_mpa'], 0)} MPa → {_f(scr['rpm_screening'], 0)} dev/dk"
            + ("" if not scr["runs_missing"] else " (yalnız çekme; birleşik referans durumu çözülmedi)") + " · " + _cl_scr_note(fe, scr),
            "Katlı çevrel çap": f"{_f(sel['folded']['circumscribed_diameter_mm'], 0)} mm"}


def _cl_compare(root: Path):
    labels = list(CLEVIS_KITS)
    sels = {k: _cl_bound(root, w) for k, w in CLEVIS_KITS.items()}
    eng = _json(Path(root) / ENGINEER / "alternative_clevis.json")
    if not any(sels.values()) or not eng:
        st.info("Karşılaştırma verisi bulunamadı (çalışma henüz üretilmedi).")
        return
    for k, v in sels.items():
        if v is None:
            st.warning(f"{k.split(' · ')[0]}: çalışma dosyası gösterilen paketin mafsal kimliğine ait değil veya yok; sütunu gösterilmedi.")
    fes = {k.split(" · ")[0]: _cl_fe_bound(root, w) for k, w in CLEVIS_KITS.items()}
    cols = {k.split(" · ")[0]: _cl_column(v, fes[k.split(" · ")[0]]) for k, v in sels.items() if v}
    obs = _print_observation(root)
    for k, v in sels.items():                                # the reported print belongs to its own joint's column only
        if v and obs is not None and obs["joint_sha256"] == v.get("identity"):
            cols[k.split(" · ")[0]]["Kanıt"] = "CAD, elle hesap, temas SE; bir kez basıldı ve elle katlandı (nitel, ölçüm yok)"
    scr = {k: clevis_kit.fe_directional_screening(v) for k, v in fes.items()}
    if all(scr.values()) and not any(s["runs_missing"] for s in scr.values()):    # stated from the data, and only on equal load cases
        new, ref = scr[SELECTED_CLEVIS], scr["CT1"]
        st.info(f"Aynı temas modeliyle, her mafsalın kendi referans yükünde ve kendi baskı (katman) yönüyle: {SELECTED_CLEVIS} "
                f"{new['criterion_label']} {_f(new['demand_mpa'], 1)} / {_f(new['allowable_mpa'], 0)} MPa ({new['label']}), CT1 "
                f"{ref['criterion_label']} {_f(ref['demand_mpa'], 1)} / {_f(ref['allowable_mpa'], 0)} MPa ({ref['label']}). Bu taramaya göre "
                f"{SELECTED_CLEVIS} referans yükte CT1'den " + ("**daha dayanıklı değildir**" if new["rpm_screening"] <= ref["rpm_screening"]
                                                                else "daha yüksek tarama değeri verir")
                + ". Seçilme nedeni açık yüzey ve stopa oturma koludur (aşağıdaki satırlar). Düğüm tepe değerleri, keşif malzeme "
                "değerleri: sınır değildir. " + SCREENING_CORRECTION + " Tablodaki «Temas SE taraması» satırı her mafsal için bu değeri de verir; "
                "yukarıdaki karşılaştırma sabit bölge listesiyle yapılmıştır ve tek başına bir sıralama kanıtı değildir.")
    own = next(v for v in sels.values() if v)["f1s_r1_own"]
    f1_key, f1 = min(((k, v) for k, v in own["strength_6000"].items() if v.get("rpm")), key=lambda kv: kv[1]["rpm"])
    f1_name = {"stop_nose_root": "stop burnu kökü", "stop_pad_root": "stop pedi kökü"}.get(f1_key, f1_key)
    cols["F1S-R1"] = {"Kanıt": "CAD + hesap; basılmadı (F1S bir kez basıldı)", "Katlanma (tam rotor, katı tarama)": "geri 140° (stop 144°)",
                      "Açık yüzey": "6,5 mm basamak", "Dış parça kütlesi / merkezkaç": f"{_f(own['distal_mass_g'])} g / {_f(own['cf_force_n'], 0)} N",
                      "Merkezkaç stopa oturtuyor mu": f"evet ({_f(own['seating_moment_nmm'], 0)} N·mm, stop {_f(own['stop_force_n'], 0)} N)",
                      "Oturma kolu e = M/P (μ = 0,3 sürtünme koluna oranı)": f"{_f(own['seating_moment_nmm'] / own['pin_force_n'])} mm "
                      f"({_f(own['seating_moment_nmm'] / own['pin_force_n'] / (0.3 * 2.0), 1)})",
                      "Pim eğilmesi / dil yatak basıncı": f"{_f(own['strength_6000']['pin_bending']['stress_mpa'], 1)} / "
                      f"{_f(own['strength_6000']['bearing_distal']['stress_mpa'], 1)} MPa",
                      "En düşük elle tarama satırı": f"{f1_name}: {_f(f1['rpm'], 0)} dev/dk",
                      "Temas SE taraması (aynı model, kendi referans yükü)": "bu modelle çözülmedi", "Katlı çevrel çap": "≈ 209 mm"}
    cols["Mühendisin özgün konsepti"] = {
        "Kanıt": "yalnız CAD değerlendirmesi", "Katlanma (tam rotor, katı tarama)": f"ileri {_f(eng['fold']['forward_clear_to_deg'], 0)}°; geri 0°",
        "Açık yüzey": "basamak yok", "Dış parça kütlesi / merkezkaç": f"{_f(eng['outer']['mass_g'], 1)} g / {_f(eng['outer']['cf_force_n'], 0)} N (menteşe 66 mm)",
        "Merkezkaç stopa oturtuyor mu": f"hayır ({_f(eng['outer']['cf_moment_about_pin_nmm'], 0)} N·mm ayırıyor)",
        "Oturma kolu e = M/P (μ = 0,3 sürtünme koluna oranı)": "oturmuyor", "Pim eğilmesi / dil yatak basıncı": "pim modellenmemiş",
        "En düşük elle tarama satırı": "yatak basıncı: 4126–5327 dev/dk",
        "Temas SE taraması (aynı model, kendi referans yükü)": "çözülmedi", "Katlı çevrel çap": "hesaplanmadı (72°'de katlı değil)"}
    st.caption("Ayrı kimlikler: her sütunun kanıtı kendisine aittir. Devirler 6000 dev/dk referans durumudur; tarama "
               "tahminleri sınır değildir. F1S-R1 sütunundaki katlanma, basamak ve katlı çap değerleri ile özgün konseptin "
               "yatak aralığı kendi kayıtlarından alıntıdır (docs/prototype_13in.md, joint_review_20261126). "
               "F1S-R1 kitinin kendi bölümü aşağıdadır.")
    names = list(next(iter(cols.values())))
    st.dataframe([{"Büyüklük": n, **{c: v.get(n, "—") for c, v in cols.items()}} for n in names], hide_index=True,
                 **figure_style.dataframe_width_kwargs())


def _clevis(root: Path):
    st.subheader("Çatal–dil mafsalı (mühendisin konsepti ve geliştirilen revizyon)")
    st.caption("Bağımsız mühendisin çatal–dil fikri, referans 13×5,5 kanatta parametrik bir mafsala geliştirildi. Seçilen "
               f"türev ({SELECTED_CLEVIS}), referans CT1, özgün konsept ve F1S-R1 ayrı kimliklerdir; hiçbirinin hesabı veya gözlemi "
               "ötekine aktarılmaz. Seçilen türev yüzey ve stopa oturma için seçilmiştir; CT1 ile dayanım karşılaştırması "
               "aynı temas modeliyle Karşılaştırma görünümündedir. Fiziksel yeterlilik: yok.")
    view = st.radio("Görünüm", CLEVIS_VIEWS, key="proto_cl_view", horizontal=True,
                    on_change=lambda: st.session_state.pop(_CL_ERROR, None))
    if view in CLEVIS_KITS:
        _cl_guard(lambda r: _cl_selected(r, CLEVIS_KITS[view]))(root)
    else:
        _cl_guard(_cl_engineer if view == ENGINEER_VIEW else _cl_compare)(root)


# ------------------------------------------------------------------------------------------ full-rotor candidates
def _fr_download_name(rec: dict) -> str:
    return f"{rec['name']}_{rec['identity'][:12]}.json"


def _fr_row(row: dict, selected: str) -> dict:
    """One candidate of the bounded study as text. A candidate without a speed has no load: a dash, never a zero."""
    load = row.get("rpm") is not None
    reasons = [*row.get("reasons", []), *row.get("reasons_load", [])]
    return {"Seçili": "●" if row["candidate"] == selected else "", "Aday": row["candidate"], "h [mm]": _f(row["hinge_radius_mm"], 1),
            "h/R": _f(row["hinge_fraction"], 2), "Devir [dev/dk]": _f(row["rpm"], 0) if load else "kapsam dışı",
            "Katlanma [°]": _f(row["travel_deg"], 0) if "travel_deg" in row else "—",
            "Merkezkaç [N]": _f(row["cf_force_n"], 0) if load and "cf_force_n" in row else "—",
            "Oturma kolu [mm]": _f(row["seating_lever_mm"]) if "seating_lever_mm" in row else "—",
            "Kalınlık oranı": f"%{100.0 * row['max_thickness_ratio']:.0f}" if "max_thickness_ratio" in row else "—",
            "Yüzey sapması [mm]": _f(row["smooth_deviation_mm"]) if "smooth_deviation_mm" in row else "—",
            "Dil yatak basıncı [MPa]": _f(row["bearing_tongue_mpa"], 1) if load and "bearing_tongue_mpa" in row else "—",
            "Eleme nedeni": " · ".join(reasons) or "—"}


def _fr_study(root, base, family, hardware, origin, speeds: dict) -> list:
    """The bounded study of one family and joint variant: every hinge fraction of the grid, each at the speed at which
    its own rotor gives the comparison thrust (from the stored study). No speed, no load."""
    rows = []
    for x in rotor_family.HINGE_FRACTIONS:
        dims, d, spec = rotor_family.candidate(root, base, family, x, hardware, origin)
        rows.append(rotor_family.screen(d, spec, dims, speeds.get(round(dims.tip_radius_mm, 3))))
    return rows


def _fr_solid(rec: dict, corrections: dict | None = None):
    """The stored solid record of a candidate: what was built and checked, with its limits."""
    m, a, sw, sc = rec["mass"], rec["aero"], rec["sweep"], rec["screening"]
    c, w = rec["loads"]["centrifugal"], rec["loads"]["with_aero"]
    st.markdown(f"**Katı modelden** (`{rec['name']}`, kimlik {rec['identity'][:12]}; tasarım modeli, baskı değil)")
    fixes = corrections or {}
    if fixes.get("corrections"):
        st.warning("**Bu kaydın düzeltmeleri** (kayıt değiştirilmedi; düzeltmeler ayrı dosyada, ayrıntı *Gerçek profil çalışması* bölümünde)\n\n"
                   + "\n".join(f"- {x['what']}" for x in fixes["corrections"] if isinstance(x, dict) and x.get("what")))
    blocked = rec["path_check"]["blocked"]
    st.dataframe([
        {"Büyüklük": "Kütle (dış kanat / iç kanat / tam rotor)", "Değer": f"{_f(m['outer_g'])} / {_f(m['inner_g'])} / {_f(m['rotor_g'])} g"},
        {"Büyüklük": "Katlanmayan ana kanadın eşit itki noktası (mafsallı adayın aerodinamik çözümü değil)", "Değer": f"{_f(a['rpm'], 0)} dev/dk, {_f(a['forward_speed_m_s'], 0)} m/s; itki {_f(a['rotor_thrust_n'])} N, "
                                                   f"mil torku {_f(a['rotor_torque_nm'], 3)} N·m, mil gücü {_f(a['rotor_power_w'], 1)} W"},
        {"Büyüklük": "Merkezkaç / pim kuvveti", "Değer": f"{_f(c['cf_force_n'], 0)} N / {_f(w['pin_force_inplane_n'], 0)} N (aero dahil)"},
        {"Büyüklük": "Stopa oturma momenti (aero dahil)", "Değer": f"{_f(w['seating_moment_nmm'], 0)} N·mm"
                                                                  + (" — oturuyor" if w["seated"] else " — OTURMUYOR")
                                                                  + f"; sürtünme momentinin {_f(w['seating_over_friction'], 1)} katı (μ = 0,3 keşif değeri)"},
        {"Büyüklük": "En düşük elle tarama satırı (yalnız merkezkaç)", "Değer": f"{sc['governing_row']}: {_f(sc['rpm_screening_centrifugal'], 0)} dev/dk "
                                                                               f"(ana kanat devrinin {_f(sc['ratio_to_equal_thrust_rpm'], 2)} katı = merkezkaç yükünün "
                                                                               f"{_f(sc['ratio_to_equal_thrust_rpm'] ** 2, 2)} katı; doğrulanmış pay değil)"},
        {"Büyüklük": "Katlanma (katı tarama)", "Değer": f"{_f(sw['clear_to_deg'], 1)}°; stop " + ("oturuyor" if sw["stop_engages"] else "OTURMUYOR")},
        {"Büyüklük": "Tam rotor (göbek, karşı kanat, pim, klips; 5° adımlarla)",
         "Değer": ("örtüşme yok" if rec["rotor_sweep"]["clear"] else "ÖRTÜŞME veya çözülemeyen poz")
                  + f"; denenen son poz {_f(max(abs(r[0]) for r in rec['rotor_sweep']['rows']), 0)}°"},
        {"Büyüklük": "İki kanat birlikte katlı (" + ", ".join(_f(r[0], 0) for r in rec["both_folded"]["rows"]) + "°)",
         "Değer": "örtüşme yok" if rec["both_folded"]["clear"] else "ÖRTÜŞME veya çözülemeyen poz"},
        {"Büyüklük": "Boşluklu yol kontrolü", "Değer": f"{rec['path_check']['poses']} poz; " + ("takılan poz yok" if not blocked else
                                                                                               f"{len(blocked)} pozda temas (pim uyumu sorusu)")},
        {"Büyüklük": "Katlı zarf", "Değer": f"{_f(rec['folded_envelope']['length_mm'], 0)} × {_f(rec['folded_envelope']['width_mm'], 0)} mm "
                                             f"(açık çap {_f(rec['folded_envelope']['deployed_diameter_mm'], 0)} mm)"},
        {"Büyüklük": "Tablaya sığma (256 mm, sınır kutusu)", "Değer": "; ".join(
            f"{k}: {_f(v['longest_mm'], 0)} mm " + ("eksen boyunca" if v["fits_axis"] else "köşegende" if v["fits_diagonal"] else "SIĞMIYOR")
            for k, v in rec["print_fit"]["parts"].items())},
    ], hide_index=True, **figure_style.dataframe_width_kwargs())
    st.caption("Elle tarama satırları keşif malzeme değerleriyle hesaplanır; bu aday için temas çözümü yoktur ve CT4 temas sonuçları bu adaya "
               "aktarılmaz. Kısa numunenin hareketi tam rotor açıklığının kanıtı değildir. Devirler karşılaştırma noktasıdır, izin verilen devir değildir.")


def _full_rotor(root: Path):
    st.subheader("Tam rotor adayı · NACA2412 şablon kontrol dalı (dört boyut ailesi)")
    st.caption("Bu bölüm proje şablonu (NACA2412) üzerindeki önceki çalışmadır ve kontrol dalı olarak tutulur; kaynak kanattan "
               "türetilen adaylar aşağıdaki *Gerçek profil çalışması* bölümündedir. “13 inç” her ailede başka bir ölçüdür; program ölçü başlangıcını kendisi seçmez. R: şaft merkezinden uca, h: şaft "
               "merkezinden mafsala, b: göbek yarıçapı. Ana kanat, proje şablonunun geometrik benzeridir (üretici CAD'i değildir). "
               "Yayımlanan CT4 kitleri ve mafsal kimliği değişmez; her aday yeni bir kimliktir. Fiziksel yeterlilik: yok.")
    a, b, c = st.columns(3)
    family = a.selectbox("Boyut ailesi", list(FR_FAMILIES), format_func=FR_FAMILIES.get, key="proto_fr_family")
    fraction = b.selectbox("Mafsal konumu h/R", list(rotor_family.HINGE_FRACTIONS), index=2, key="proto_fr_fraction")
    hardware = c.selectbox("Mafsal", list(FR_HARDWARE), format_func=FR_HARDWARE.get, key="proto_fr_hardware")
    origin = None
    if family == "D":
        origin = st.radio("Sabit bölümün 13 inçi nereden ölçülüyor?", list(FR_ORIGINS), format_func=FR_ORIGINS.get, index=None,
                          key="proto_fr_origin", horizontal=True)
    study = _json(Path(root) / FULL_ROTOR / "families.json")
    try:
        base = clevis.ClevisSpec(**json.loads((Path(root) / CLEVIS_KITS[next(iter(CLEVIS_KITS))]["kit"] / "spec.json").read_text(encoding="utf-8"))["clevis"])
        dims, d, spec = rotor_family.candidate(root, base, family, fraction, hardware, origin)
    except rotor_family.DimensionError as exc:
        st.info(str(exc))
        st.button("Aileyi tara (katı model yok, ≈ 5 s)", key="proto_fr_run", disabled=True)
        return
    ident = rotor_family.identity(d, spec, dims)
    st.caption(f"`{spec.name}` · kimlik {ident[:12]} · D = {_f(dims.diameter_mm, 1)} mm · R = {_f(dims.tip_radius_mm, 1)} mm · "
               f"h = {_f(dims.hinge_radius_mm, 1)} mm · b = {_f(dims.hub_radius_mm, 1)} mm · göbek dışı sabit bölüm {_f(dims.fixed_span_mm, 1)} mm · "
               f"hareketli bölüm {_f(dims.outer_span_mm, 1)} mm" + ("" if origin is None else f" · 13 inç {FR_ORIGINS[origin]} ölçüldü"))
    key = (family, hardware, origin)
    if study is None:
        st.info("Kayıtlı aile çalışması bulunamadı: eşit itki devirleri olmadan yük hesaplanmaz.")
    speeds = {}
    try:
        for p in (study or {}).get("parents", []):
            eq = next((r for r in p["equal_thrust"] if r.get("status") == "ok" and [r["speed_m_s"], r.get("reference_rpm")] == study["ranges"]["screen_at"]), None)
            if eq is not None:
                speeds[round(p["tip_radius_mm"], 3)] = float(eq["rpm"])
    except (KeyError, TypeError, AttributeError, ValueError):
        st.warning("Kayıtlı aile çalışması bozuk veya eksik: eşit itki devirleri okunamadı, yük hesaplanmaz.")
        speeds = {}
    if st.button("Aileyi tara (katı model yok, ≈ 5 s)", key="proto_fr_run",
                 help="Seçilen aile ve mafsal için bütün mafsal konumları: katlanma, oturma, kalınlaşma, elle gerilmeler, tablaya sığma."):
        st.session_state[_FR] = {"key": key, "rows": _fr_study(root, base, family, hardware, origin, speeds)}
    held = st.session_state.get(_FR)
    if held is None:
        st.info("Bu oturumda tarama henüz çalıştırılmadı: düğmeyle başlatın.")
    elif held["key"] != key:
        st.warning("Girdiler değişti: son tarama başka bir aile veya mafsal içindir; tablo gizlendi, yeniden çalıştırın.")
    else:
        st.dataframe([_fr_row(r, spec.name) for r in held["rows"]], hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Her aday, kendi rotorunun 13 inç referansla aynı itkiyi (8 m/s ileri hızda, referans 6000 dev/dk noktası) verdiği devirde "
                   "yüklenir; bu devir karşılaştırma noktasıdır, izin verilen devir değildir. Kütle ve yük kesit şeritlerinden gelir "
                   "(mafsal gövdesi dahil değil); elenen adaylar nedenleriyle tabloda kalır.")
    rec = _json(Path(root) / FULL_ROTOR / "candidates" / spec.name / "candidate.json")
    if rec is None:
        st.info("Bu aday için katı model sonucu yok (yalnız tarama). Katı model, yük ve katlanma kontrolü "
                "`full_rotor_20261202/tools/candidate.py` ile üretilir.")
    elif not isinstance(rec, dict) or rec.get("identity") != ident or rec.get("name") != spec.name or rec.get("physical_qualification") is not False:
        st.warning("Kayıtlı katı model sonucu başka bir adaya ait (kimlik uyuşmuyor): gösterilmedi.")
    elif not isinstance(rec.get("aero"), dict) or speeds.get(round(dims.tip_radius_mm, 3)) is None \
            or abs(float(rec["aero"].get("rpm", float("nan"))) - speeds[round(dims.tip_radius_mm, 3)]) > 1e-6:
        st.warning("Kayıtlı katı model sonucu, aile çalışmasındaki güncel eşit itki devriyle hesaplanmamış: gösterilmedi "
                   "(candidate.py yeniden çalıştırılmalı).")
    else:
        def shown(_root):
            _fr_solid(rec, _json(Path(root) / FULL_ROTOR / "candidates" / spec.name / "candidate_corrections.json"))
            image = Path(root) / FULL_ROTOR / "candidates" / spec.name / "rotor.png"
            if image.is_file():
                st.image(str(image), caption="Açık ve katlı rotor (katı modelden; tasarım modeli)")
            st.download_button("Aday kaydını indir (JSON)", json.dumps(rec, ensure_ascii=False, indent=1).encode("utf-8"), _fr_download_name(rec),
                               "application/json", key="proto_fr_json")
        _cl_guard(shown)(root)


# ------------------------------------------------------------------------------------------ real-profile study
def _rp_point(row: dict, key: str) -> str:
    p = row.get(key) or {}
    if p.get("status") != "ok":
        return "kapsam dışı"
    return f"{_f(p['rpm'], 0)} dev/dk · {_f(p['power_w'], 1)} W · {_f(p['torque_nm'], 3)} N·m"


def _rp_candidate(rec: dict, fe: dict | None):
    """One built candidate: every block says which blade and which model it is (parent, candidate, bound; hand, solid, FE)."""
    ident, dims = rec.get("identity", {}), rec.get("dimensions", {})
    st.markdown(f"**`{ident.get('name')}`** · {ident.get('basis')} · kimlik {str(ident.get('candidate_sha256'))[:12]} · "
                f"D = {_f(dims.get('diameter_mm'), 1)} mm · h = {_f(dims.get('hinge_radius_mm'), 1)} mm · tasarım modeli, baskı değil")
    fail = rec.get("build_failure")
    if isinstance(fail, dict):
        st.error(f"Bu adayın mafsalı geçerli katı olarak kurulamadı: {fail.get('reason')}. Kütle, yük, katlanma ve dayanım değeri verilmez; "
                 "aşağıdaki aerodinamik satırlar katlanmayan ana kanadındır.")
    aero_block = rec.get("aero")
    if isinstance(aero_block, dict):
        st.markdown("*Aerodinamik (şerit kuramı, 2-B XFOIL polarları; ortak itki ve ileri hız)*")
        st.dataframe([{"İleri hız [m/s]": _f(r["speed_m_s"], 0), "İtki [N]": _f(r["thrust_n"]),
                       "Katlanmayan ana kanat": _rp_point(r, "parent"), "Aday (mafsal bölgesi kendi kesitleriyle)": _rp_point(r, "candidate"),
                       "Modellenmeyenler için ek (mafsal açıklığı itkisiz + Cd = 1 varsayımı)": _rp_point(r, "bound"), "Askı, aday": _rp_point(r, "hover_candidate")}
                      for r in aero_block.get("points", [])], hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Modellenmeyenler: " + "; ".join(aero_block.get("not_modelled", [])) + ". Kök kesmesi: "
                   + str(aero_block.get("root_cutout", "")) + ". “Kapsam dışı” eksik polar kapsamıdır, başarısız performans değildir.")
    rows = []
    for name, e in (rec.get("loads") or {}).items():
        ld = e.get("with_aero") or e.get("centrifugal") or {}
        rows.append({"Yük noktası": name, "Yük noktası devri [dev/dk]": _f(e.get("rpm"), 0), "Pim kuvveti [N]": _f(ld.get("pin_force_inplane_n"), 1),
                     "Oturma momenti [N·mm]": _f(ld.get("seating_moment_nmm"), 0) + (" (oturuyor)" if ld.get("seated") else " (OTURMUYOR)"),
                     "Pim çifti: kord / span ekseni [N·mm]": f"{_f(ld.get('pin_couple_about_chord_nmm'), 0)} / {_f(ld.get('pin_couple_about_span_nmm'), 0)}"
                     if "pin_couple_about_chord_nmm" in ld else _f(ld.get("pin_couple_nmm"), 0),
                     "Aero dahil": "evet (tam kuvvet ve moment)" if ld.get("aero_included") else "hayır"})
    if rows:
        st.markdown("*Yük seti (katı modelin kütlesiyle; her satır kendi devrinde)*")
        st.dataframe(rows, hide_index=True, **figure_style.dataframe_width_kwargs())
    sc = rec.get("screening") or {}
    for case, label in (("centrifugal", "yalnız merkezkaç"), ("with_aero", "aero dahil")):
        g = sc.get(case)
        if isinstance(g, dict) and "status" in g:
            st.caption(f"Elle tarama ({label}, {sc.get('load_point')}): kanat oturmuyor, el satırı kurulmadı.")
        elif isinstance(g, dict):
            st.caption(f"Elle tarama ({label}, {sc.get('load_point')}; keşif malzeme değerleri, güvenlik katsayısı dahil kullanım oranı; "
                       "mafsal çifti iki yolundan yüksek olanına yazılır): "
                       f"basılı gövdeler {g['printed_bodies']['row']} {_f(g['printed_bodies']['utilisation'], 2)} · "
                       f"metal pimli mafsal {g['metal_pin_joint']['row']} {_f(g['metal_pin_joint']['utilisation'], 2)} · "
                       f"basılı pim {g['printed_pin']['row']} {_f(g['printed_pin']['utilisation'], 2)}. Doğrulanmış pay değildir.")
    sw, play, reach = rec.get("sweep"), rec.get("play"), rec.get("rotor_reach")
    if isinstance(sw, dict):
        facts = [{"Büyüklük": "Katlanma, anma (tam kanatlar, 1° adım, uç 0,25°'ye inceltildi)",
                  "Değer": f"{_f(sw['clear_to_deg'], 2)}°; stop " + ("oturuyor" if sw.get("stop_engages") else "OTURMUYOR")
                           + ("" if not sw.get("failed_poses_deg") else f"; çözülemeyen pozlar {sw['failed_poses_deg']}")}]
        if isinstance(reach, dict):
            near = reach.get("within_reach") or []
            facts.append({"Büyüklük": "Rotorun geri kalanı (göbek, karşı kanat, karşı pim/klips; her katlanma açısı)",
                          "Değer": ("erişim dışı: pim noktasından uzaklıklar erişim yarıçapından büyük" if not near else "ERİŞİM İÇİNDE: " + ", ".join(near))
                                   + (" (rijit gövdeler, anma geometrisi; erişim yarıçapı özel kayıtta" if "reach_mm" not in reach else
                                      f" (rijit gövdeler, anma geometrisi; erişim {_f(reach.get('reach_mm'), 1)} mm")
                                   + f" + boşluk payı {_f(reach.get('play_allowance_mm'), 2)} mm; katı tarama değil, geometrik dışlama)"})
        if isinstance(play, dict):
            per = (play.get("played_travel") or {}).get("per_pose_deg") or {}
            for label, group in (("Yanaklar arasında eğilmiş/kaymış uç pozlar: temassız katlanma",
                                  {k: v for k, v in per.items() if not k.startswith("in-plane") and k != "nominal"}),
                                 ("En gevşek basılı pimin düzlem içi kayması (tek başına ve, kayıtta varsa, yanak durumlarıyla birleşik): temassız katlanma",
                                  {k: v for k, v in per.items() if k.startswith("in-plane")})):
                worst = None if not group or any(v is None for v in group.values()) else min(group, key=group.get)
                facts.append({"Büyüklük": label + f" (kısa mafsal; {len(group)} örneklenmiş poz, kanıt değil)",
                              "Değer": "çözülemedi" if worst is None else f"{_f(group[worst], 2)}°'ye kadar (sınırlayan poz: {worst})"})
            facts.append({"Büyüklük": "Pim uyumu: arayüz başına radyal boşluk / dış kanadın düzlem içi kayması",
                          "Değer": "; ".join(f"{n}: {_f(v['radial_clearance_per_interface_mm'], 2)} / {_f(v['tongue_in_plane_float_mm'], 2)} mm"
                                             for n, v in (play.get("fits") or {}).items())})
            facts.append({"Büyüklük": "Oturmuş açık açının pime göre kayması",
                          "Değer": "; ".join(f"{n}: {_f(v, 2)}°" for n, v in (play.get("seated_angle_shift_deg") or {}).items())})
        if isinstance(rec.get("play_failure"), dict):          # a play stage that could not be run is said, not left blank
            facts.append({"Büyüklük": "Oynamalı (boşluklu) katlanma denetimi", "Değer": "BAŞARISIZ: kısaltılmış mafsal geçerli katı olarak kurulamadı; "
                                                                               "hiçbir oynamalı poz denetlenmedi"})
        env = rec.get("folded_envelope_solids")
        if isinstance(env, dict) and "length_mm" not in env:      # a source-derived rotor: the folded size gives the chord at the hinge back
            facts.append({"Büyüklük": "Katlı zarf (katılardan)", "Değer": "özel mühendislik paketinde (katlı boy, kaynak kanadın mafsaldaki kordunu geri verir)"})
        elif isinstance(env, dict):
            facts.append({"Büyüklük": "Katlı zarf (katılardan)", "Değer": f"{_f(env['length_mm'], 0)} × {_f(env['width_mm'], 0)} × {_f(env['height_mm'], 0)} mm; "
                                                                      f"boy açık çapın {_f(100 * env['length_over_deployed'], 0)} %'i"})
        st.markdown("*Hareket (katı model)*")
        st.dataframe(facts, hide_index=True, **figure_style.dataframe_width_kwargs())
    bound_to = isinstance(fe, dict) and fe.get("name") == ident.get("name") and fe.get("joint_sha256") == ident.get("joint_sha256")
    if bound_to:                                                # and to the load record it was solved at
        rc = fe.get("reference_loads") or {}
        e = (rec.get("loads") or {}).get(rc.get("load_point")) or {}
        now = (e.get("with_aero") or e.get("centrifugal") or {}).get("pin_force_inplane_n")
        bound_to = isinstance(now, (int, float)) and isinstance(rc.get("pin_force_n"), (int, float)) and abs(now - rc["pin_force_n"]) <= 0.005 * abs(now)
    if isinstance(fe, dict) and not bound_to:
        st.warning("Temas çözümü özeti bu adayın güncel mafsal kimliğiyle veya yük kaydıyla eşleşmiyor: gösterilmedi.")
    elif isinstance(fe, dict) and fe.get("physical_qualification") is False:
        done = [r for r in fe.get("runs", []) if r.get("converged")]
        mesh = fe.get("mesh_study") or {}

        def mesh_word(label):
            m = mesh.get(label.split("_")[0]) or {}
            v = ((m.get("quantities") or {}).get("governing_ratio_to_allowable") or {}).get("verdict")
            return "ağ çalışması yok veya eksik: ifade yok" if not m.get("complete") or not v else \
                ("ağdan bağımsız (son adım ≤ %5)" if v == "mesh-converged" else "ağa duyarlı (tepe değer ağla değişiyor)")
        st.markdown(f"*Temaslı FE (bu adayın kendi numunesi; yük noktası: {rc.get('load_point')}, aero yükü "
                    f"{'dahil' if rc.get('aero_included') else 'YOK (yalnız merkezkaç)'}; {len(done)} / {len(fe.get('runs', []))} koşu yakınsadı)*")
        st.dataframe([{"Durum": r["label"], "Pim": f"{clevis_kit.PIN_TR.get(r['pin']['material'], r['pin']['material'])} Ø{_f(r['pin']['diameter_mm'], 2)}",
                       "Düğüm": r.get("nodes"), "Belirleyici ölçüt": (clevis_kit.FE_CRITERIA.get(r["governing"]["criterion"], r["governing"]["criterion"])
                                                                      + (" (yalnız basılı gövdeler; pim için hüküm yok)" if r.get("printed_pin") else "")) if r.get("governing") else "—",
                       "Gerilme / keşif sınırı [MPa]": f"{_f(r['governing']['mpa'], 1)} / {_f(r['governing']['allowable_mpa'], 0)}" if r.get("governing") else "—",
                       "Kullanım (güvenlik katsayılı)": _f(r.get("utilisation_with_safety_factor"), 2),
                       "Ağ çalışması (bu yük durumu)": mesh_word(r["label"])} for r in done],
                     hide_index=True, **figure_style.dataframe_width_kwargs())
        open_ = (fe.get("unresolved") or {}).get("runs") or []
        own = abs(rc.get("pin_couple_nmm") or 0.0)                 # the couple the tab really applied in the solved combined runs
        over = sorted({round(r["applied"]["couple_about_chord_axis_nmm"]) for r in done if "combined" in r["label"] and isinstance(r.get("applied"), dict)
                       and abs(r["applied"]["couple_about_chord_axis_nmm"] - own) > 0.05 * own})
        st.caption("İzotrop rijitlikte çözüm, gerilmeler baskı yönünden türetilen malzeme eksenlerinde okunur (malzeme ekseni taraması; doğrulanmış "
                   "ortotrop model değil). " + ("Çözülmeyen veya yakınsamayan koşular: " + ", ".join(open_) + ". " if open_ else "")
                   + (f"Birleşik koşularda yük kulağı kord ekseni etrafında {', '.join(map(str, over))} N·mm vermiştir (adayın kendi çifti {_f(own, 0)} N·mm); "
                      "düzeltilmiş yükle yeniden koşulmadı. " if over else "")
                   + ("Basılı pimli koşuda pimdeki en yüksek çekme, modelin pimi ekseni boyunca tuttuğu tek düğümdedir (nokta mesnet gerilmesi, eğilme "
                      "değil): basılı pim için hüküm yok, satır yalnız basılı gövdeleri değerlendirir. " if any(r.get("printed_pin") for r in done) else "")
                   +"Span ekseni etrafındaki çift (burulma) yük kulağıyla uygulanamaz: hiçbir koşuda yoktur.")
    elif rec.get("identity"):
        st.info("Bu aday için temas çözümü kaydı yok: elle tarama satırları temas çözümü değildir.")


_STUDY_TR = {"converged": "yakınsadı", "not converged": "yakınsamadı", "not a refinement study": "inceltme çalışması değil",
             "insufficient levels": "seviye yetersiz"}


def _seat_retention(root: Path):
    """The seat revision: seat alternatives measured on the solids, its own contact runs with their identities, every mesh verdict apart."""
    base = Path(root) / SEAT_RETENTION
    alt = _json(base / "seat_alternatives.json")
    if isinstance(alt, dict) and alt.get("kind") == "pyfoldable.prototype.seat_alternatives/1" and alt.get("physical_qualification") is False:
        st.subheader("Pim başı yuvası ve tutma düzeni (2026-12-04)")
        st.caption("Mafsal, kalınlaştırılmış kanat kesitinden kesilir ve bu kesit düz değildir: basılı kitlerdeki 5 mm yarıçaplı düzlükler yalnız "
                   "yüzeyin mafsal düzleminin üstünde kaldığı yerde vardır. Tabloda her yuva tasarımı için, yuvarlak bir taşıma elemanının "
                   "(pul, pim başı) halkasının ne kadarının altında düzleme kadar yanak bulunduğu ve halkanın içinde düzlemin üstünde kalan "
                   "yanak hacmi çatal katısı üzerinde ölçülmüştür. Bunlar CAD örtüşmesidir; yük altındaki temas alanı değildir.")
        rows = []
        for design, d in (alt.get("designs") or {}).items():
            for el, e in (d.get("elements") or {}).items():
                p, m = e.get("plus_w") or {}, e.get("minus_w") or {}
                rows.append({"Yuva": design, "Eleman": el,
                             "Desteklenen pay, +w / −w [%]": f"{_f(100 * p.get('supported_share', float('nan')), 0)} / {_f(100 * m.get('supported_share', float('nan')), 0)}",
                             "Halka içinde düzlemin üstünde kalan [mm³]": f"{_f(p.get('proud_inside_ring_mm3'), 2)} / {_f(m.get('proud_inside_ring_mm3'), 2)}",
                             "Halka altında en ince yanak [mm]": f"{_f(p.get('mean_cheek_thinnest_wedge_mm'), 2)} / {_f(m.get('mean_cheek_thinnest_wedge_mm'), 2)}"})
        st.dataframe(rows, hide_index=True, **figure_style.dataframe_width_kwargs())
    for f in sorted((base / "candidates").glob("*/motion.json")) if (base / "candidates").is_dir() else []:
        m = _json(f)
        if not isinstance(m, dict) or m.get("kind") != "pyfoldable.prototype.played_motion/2" or m.get("physical_qualification") is not False:
            continue
        try:
            p, n = m["played"], m["nominal_fold"]
            a, b, c = p["a_whole_pose_set_clear"], p["b_passable_with_reduced_float"], p["c_stopped_or_unresolved"]
            st.caption(f"Katlanma, `{m['name']}` (rijit anma katıları, örneklenmiş durumlar; sürekli bir aralık için kanıt değildir). Anma katlanması, tam "
                       f"kanatlar: {_f(n['clear_to_deg'], 2)}°'ye kadar temiz, {_f(p['nominal_contact_deg'], 2)}°'de temas. Boşluklu hareket "
                       f"({p['poses_solved']}/{p['poses_in_the_set']} poz, {p['states_solved']} durum), üç ayrı ifade: (a) her poz tüm boşluğuyla temiz: "
                       f"{_f(a['from_deg'], 0)}°–{_f(a['to_deg'], 0)}°; (b) düzlem içi boşluğun bir kısmından vazgeçilince geçilebilir: {_f(b['to_deg'], 0)}°'ye "
                       f"kadar; (c) sıkışan durum: {c['binding_states']}, çözülemeyen durum: {c['unresolved_states']}. Çözülemeyen ya da engellenen bir uç "
                       "\"temiz\" sayılmaz.")
        except (KeyError, TypeError):
            st.warning(f"{f.parent.name}: katlanma kaydı okunamadı.")
    sl = _json(base / "slicer_summary.json")
    if isinstance(sl, dict) and sl.get("physical_qualification") is False and isinstance(sl.get("summary_text"), str):
        if "FUNCTIONAL-RISK" in sl["summary_text"]:
            st.caption("Dilimleme referansı (komut satırı; baskı ve ölçüm yok): takım yolu incelemesi işlevsel yüzeylere değen kusurlar işaretledi "
                       "(stop yüzü ve alt kuyruk kökü destek üstünde, yarık ağzında kenarlık, delik tavanı boşluk üstünde). Numune paketi bu yüzden bir "
                       "tasarım taslağıdır, hazır baskı talimatı değildir. Ayrıntı kaydın README dosyasındadır.")
        else:
            st.caption("Dilimleme referansı (komut satırı; baskı ve ölçüm yok): takım yolu incelemesi işlevsel yüzeye değen bir kusur işaretlemedi.")
    _contact_record(base, "Yuva revizyonunun temas çözümleri (temas modeli 3, r2)",
                    "Bu koşular kendi fiziksel durum kimliğini taşır: yük durumu, okunan iki katının özeti, pim ve deliği, baş ve tutucu ölçüleri, "
                    "eksenel boşluk, sürtünme, yük noktası ve bağlantısı. Ağ seviyeleri aynı fiziksel durumu paylaşır, ağ kimlikleri farklıdır. "
                    "Kök yakınsaması, temas yakınsaması, belirleyici çekme yakınsaması ve çözücü yakınsaması ayrı iddialardır; aşağıda her "
                    "büyüklüğün hükmü ayrı verilir. Donanım geçicidir (satın alınmış ya da ölçülmüş parça yok). Fiziksel nitelik yok.",
                    all_studies=True)


def _rotor_loads(root: Path):
    """Contact model 3 of the candidates' specimens: what was loaded, which runs count, what the mesh studies say."""
    _contact_record(Path(root) / ROTOR_LOADS, "Yük aktarımı, pim tutma ve kuyruk kökü (temas modeli 3)",
                    "Dış kanadın merkezkaç ve aerodinamik dış yükü, pim noktası etrafında altı bileşenle uygulanır (elle dengelenmiş bir pim veya stop "
                    "tepkisi değil); pim baş ve tutucu temasıyla tutulur; yük ve denge, çözümden önce ve sonra iki nokta etrafında denetlenir. Denetimi "
                    "geçmeyen koşu sayılmaz. Karşılaştırma koşuları (tek düğümden tutulan pim, fikstürün tek kuvveti, başka bağlantı) etiketinde "
                    "ve Amaç sütununda ayrıdır. Fiziksel nitelik yok: keşif malzeme değerleri, ölçüm yok, izinli devir değil.")


def _contact_record(base: Path, heading: str, caption: str, all_studies: bool = False):
    files = sorted((base / "candidates").glob("*/fe_summary.json")) if (base / "candidates").is_dir() else []
    if not files:
        return
    st.subheader(heading)
    st.caption(caption)
    for f in files:
        s, name = _json(f), f.parent.name
        if (not isinstance(s, dict) or s.get("kind") != "pyfoldable.prototype.contact_summary/3" or s.get("physical_qualification") is not False
                or not name.startswith(str(s.get("candidate")))):
            st.warning(f"{name}: özet bu modelin kaydı değil veya nitelik beyanı eksik: gösterilmedi.")
            continue
        st.markdown(f"**`{name}`**")
        ref = (s.get("load_points") or {}).get(s.get("reference_point")) or {}
        w = ref.get("wrench") or []
        if len(w) == 6:
            st.caption(f"Referans yük noktası ({s.get('reference_point')}, {_f(ref.get('rpm'), 0)} dev/dk), mafsal ekseninde (x kord, y açıklık, z pim): "
                       f"F = ({'; '.join(_f(x, 2) for x in w[:3])}) N, M = ({'; '.join(_f(x, 1) for x in w[3:])}) N·mm.")
        rows = []
        for r in s.get("runs", []):
            ok = bool(r.get("usable"))
            g = ((r.get("utilisation") or {}).get("governing") or {}) if ok else {}
            stop = ((r.get("sharing") or {}).get("stop") or {}).get("force_n") if ok else None
            rows.append({"Koşu": r.get("label"), "Amaç": {"rotor_equivalent": "rotor eşdeğeri", "fixture": "fikstür"}.get(r.get("purpose"), r.get("purpose") or "—"),
                         "Sayılıyor mu": "evet" if ok else "HAYIR: " + "; ".join(r.get("reasons") or ["neden kaydedilmemiş"]),
                         **({"Kimlik": "saklı" if str(r.get("identity") or "").startswith("stored") else "kayıtlı alanlardan" if r.get("identity") else "—"}
                            if all_studies else {}),
                         "Belirleyici ölçüt (basılı gövdeler)": f"{clevis_kit.FE_CRITERIA.get(g.get('criterion'), g.get('criterion'))} · {g.get('zone')}" if g else "—",
                         "Gerilme / keşif sınırı [MPa]": f"{_f(g['mpa'], 1)} / {_f(g['allowable_mpa'], 0)}" if g else "—",
                         "Kullanım (güvenlik katsayılı)": _f(g["utilisation_with_safety_factor"], 2) if g else "—",
                         "Stop kuvveti [N]": _f(math.sqrt(sum(x * x for x in stop)), 2) if stop else "—"})
        st.dataframe(rows, hide_index=True, **figure_style.dataframe_width_kwargs())
        if all_studies:                                # every judged quantity with its own verdict, not one verdict for the model
            judged = [{"Büyüklük": k, "Değerler (kabadan inceye)": ", ".join(_f(x, 2) for x in v.get("values", []) if x is not None) or "—",
                       "Hüküm": _STUDY_TR.get(v.get("verdict"), str(v.get("verdict"))), "Neden": v.get("why") or "—"}
                      for k, v in (s.get("mesh_studies") or {}).items() if isinstance(v, dict) and v.get("verdict") in _STUDY_TR
                      and v.get("verdict") != "insufficient levels"]
            if judged:
                st.dataframe(judged, hide_index=True, **figure_style.dataframe_width_kwargs())
                st.caption("Sınırın altındaki bir değer yakınsama değildir; bir büyüklüğün yakınsaması başka bir büyüklük için kanıt değildir.")
            continue
        for k, v in (s.get("mesh_studies") or {}).items():
            # only the quantities the record judges: peaks of a fixed region and the governing ratio
            if isinstance(v, dict) and v.get("verdict") in ("converged", "not converged") and k.endswith(("_max", "governing_ratio")):
                st.caption(f"Ağ çalışması · {k}: {', '.join(_f(x, 2) for x in v.get('values', []) if x is not None)} → "
                           + ("yakınsadı" if v["verdict"] == "converged" else "yakınsamadı") + f" ({v.get('why')}). Sınırın altındaki bir değer yakınsama değildir.")


def _real_profile(root: Path):
    st.subheader("Gerçek profil çalışması (kaynak kanattan türetilmiş adaylar)")
    base = Path(root) / REAL_PROFILE
    src, study = _json(base / "source_geometry.json"), _json(base / "families_source.json")
    if not isinstance(src, dict) or not isinstance(study, dict):
        st.info("Gerçek profil çalışmasının kayıtları bulunamadı.")
        return
    try:
        s, used = src["source"], src["sections_used"]
        st.caption(f"Kaynak: {s['title']} ({s['version']}), SHA-256 {s['sha256'][:12]}; dosya özeldir ve depoda yoktur. Kesitler: {used['first']['id']} "
                   f"(UIUC) → {used['second']['id']} (dosyanın kendi eşdeğerlik notu). Eşdeğer kesitli bir yeniden kurulumdur, üreticinin CAD'i "
                   "değildir. Beş ayrı şey ayrı tutulur: kaynak geometri · katlanmayan ana kanat performansı · adayın kendi performansı · katı "
                   "model hareketi ve FE taraması · dilimleyici kanıtı. Fiziksel ölçüm yoktur; fiziksel yeterlilik: yok.")
        k = next(i for i, t in enumerate(study["targets"]) if [t["speed_m_s"], t["reference_rpm"]] == study["ranges"]["screen_at"])
        asis = study["source_as_is_13in"][k]
        rows = [{"Rotor": "13 inç, kaynak (baskı değişikliği yok)", "Çap [mm]": _f(src["baselines"]["src-asis"]["diameter_mm"], 1),
                 "Eşit itki noktası (ana kanat)": _rp_point({"p": asis}, "p")}]
        for p in study["parents"]:
            rows.append({"Rotor": "basılabilir ana kanat" if p.get("polar_set") else "polar seti üretilmedi", "Çap [mm]": _f(p["diameter_mm"], 1),
                         "Eşit itki noktası (ana kanat)": _rp_point({"p": p["equal_thrust"][k]}, "p") if p.get("polar_set") else "hesaplanmadı"})
        t = study["targets"][k]
        st.markdown(f"*Katlanmayan ana kanatlar, {_f(t['thrust_n'])} N itki ve {_f(t['speed_m_s'], 0)} m/s ileri hızda* (geçici karşılaştırma noktası; "
                    "hava aracı gereksinimi değildir)")
        st.dataframe(rows, hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Ayarlanabilir devir, yeterli motor torku veya gücü demek değildir: büyük rotor daha az güç ama daha çok tork ister. Motor "
                   f"bilinmiyor. Şerit modeli {study['aero_span_r_over_R'][0]} R'den başlar (kök kesmesi).")
        cands = study["candidates"]
        inside = [c for c in cands if "reasons" in c and not c["reasons"] and not c.get("reasons_load")]
        st.markdown(f"*Mafsal taraması*: {len(cands)} aday, {len(inside)} tanesi gerekli koşulları sağlıyor (yalnız merkezkaç yüküyle el taraması), "
                    f"{sum(bool(c.get('nondominated')) for c in cands)} tanesi baskın olmayan. Taramadan geçmek uygunluk demek değildir: itki eğilmesi "
                    "taramada yoktur ve mafsal çifti iki yolundan düşük olanıyla kabul edilir. Ağırlıklı puan yoktur; elenenler nedenleriyle kayıttadır.")
        sizes = sorted({round(c["diameter_mm"], 1) for c in inside})
        size = st.selectbox("Rotor çapı [mm]", sizes, key="proto_rp_size") if sizes else None
        shown = sorted((c for c in inside if round(c["diameter_mm"], 1) == size and c.get("nondominated")),
                       key=lambda c: c.get("thickness_order", 0))[:25]        # the order by thickness ratio is public, the ratio is not
        st.dataframe([{"Kaynak-türevi aday": c["candidate"], "h/R": _f(c["hinge_fraction"], 2), "Katlanma, yasa [°]": _f(c["travel_deg"], 0),
                       "Oturma / sürtünme kolu": _f(c.get("seating_ratio"), 1), "Kullanım (metal pim)": _f(c["max_utilisation_metal_pin"], 2),
                       "Çift: pim yolu / yüz yolu": f"{_f(c.get('couple_pin_path_utilisation'), 2)} / {_f(c.get('couple_face_path_utilisation'), 2)}"}
                      for c in shown], hide_index=True, **figure_style.dataframe_width_kwargs())
        st.caption("Katlı boy, kalınlık oranı ve yüzey sapması bu tabloda gösterilmez: kaynak kanadın mafsaldaki kordunu ve kalınlığını geri "
                   "verdikleri için özel mühendislik paketindedir (baskın olmayan küme yine onlarla kurulmuştur; satırlar kalınlık oranı sırasındadır). "
                   "Katlanma açısı burada geometrik yasadan "
                   "gelir; katı tarama değeri kurulan adayın kaydındadır. Yükler katlanmayan ana kanadın eşit itki devrindedir. Yeniden kurulan "
                   "kesitlerin alanı uç bölgesinde dosyanın kendi alan sütunundan küçüktür: gerçek kanat daha ağır olabilir (kaynak geometri "
                   "kaydında bölge bölge, aday kaydında dış kanat için oranı verilir).")
    except (KeyError, TypeError, IndexError, StopIteration, ValueError, AttributeError):
        st.warning("Gerçek profil çalışmasının kayıtları bozuk veya eksik: gösterilmedi.")
        return
    built = sorted(p.parent.name for p in (base / "candidates").glob("*/candidate.json"))
    if built:
        name = st.selectbox("Katı modeli kurulan aday", built, key="proto_rp_candidate")
        rec = _json(base / "candidates" / name / "candidate.json")
        if not isinstance(rec, dict) or rec.get("physical_qualification") is not False or (rec.get("identity") or {}).get("name") != name:
            st.warning("Bu adayın kaydı okunamadı veya başka bir adaya ait: gösterilmedi.")
        else:
            def shown_candidate(_root):
                _rp_candidate(rec, _json(base / "candidates" / name / "fe_summary.json"))
                image = base / "candidates" / name / "rotor.png"
                if image.is_file():
                    st.image(str(image), caption="Açık ve katlı rotor (katı modelden; tasarım modeli)")
                st.download_button("Aday kaydını indir (JSON)", (base / "candidates" / name / "candidate.json").read_bytes(),
                                   f"{name}_{str(rec['identity'].get('candidate_sha256'))[:12]}.json", "application/json", key="proto_rp_json")
            _cl_guard(shown_candidate)(root)
    ref = base / "process_reference_ct4"
    man = _json(ref / "manifest.json")
    if isinstance(man, dict) and isinstance(man.get("status"), dict):
        st.markdown("*CT4 baskı süreci referansı (kayıtlı Bambu Studio projeleri)*")
        st.caption(f"{man['status'].get('summary', '')}. Yayımlanmış CT4 geometrisi değişmedi; değişen yalnız süreçtir ve ayrı kimlikle tutulur.")
        for i, fn in enumerate(("CT4_01B_process_reference.3mf", "CT4_01A_process_reference.3mf")):
            f = ref / fn
            if f.is_file() and (man.get("files") or {}).get(fn, {}).get("sha256") == hashlib.sha256(f.read_bytes()).hexdigest():
                st.download_button(f"{fn} (proje, ayarlar ve G-kodu)", f.read_bytes(), fn, "application/octet-stream", key=f"proto_rp_3mf_{i}")
            else:
                st.warning(f"{fn}: dosya yok veya kayıtlı özetle uyuşmuyor; indirme sunulmadı.")


# ---------------------------------------------------------------------------------------------------------- page
def render_prototype(root: Path):
    head = st.container()
    base = design.default_design(root)
    values = _inputs(base)
    try:
        d, problem = _design(root, values), None
    except (TypeError, ValueError, OSError) as exc:
        d, problem = None, str(exc)
    with head:
        st.subheader("Prototip · basılabilir 13 inç katlanır pervane")
        st.caption("Montaj ve mekanizma prototipi için üretim geometrisi: B-rep katılar (build123d/OpenCASCADE), "
                   "STEP/STL/3MF. Tasarım ve Görseller’deki görüntüleme ağından ve açılma–kapanma çevrimindeki mekanik "
                   "modelden ayrıdır. Ağır hesaplar yalnız kendi düğmesiyle başlar. Fiziksel yeterlilik: yok.")
        st.warning("**Eksik sahip girdileri**\n\n" + "\n".join(f"- {m}" for m in (d or base).missing_owner_inputs()))
    if d is None:
        st.error("Tasarım kurulamadı: " + problem)
        return
    d0, d = d, _with_record(d)
    errors = design.validate(d)
    if not errors:
        st.caption(_planes(d))
    o = d.operating
    aero = o.distal_thrust_n is not None or o.distal_drag_n is not None
    if aero and o.distal_aero_radius_mm is None:
        errors.append("Distal itki veya sürükleme verildiğinde aero kuvvet yarıçapı da girilmeli.")
    for e in errors:
        st.error(e)
    if aero and o.max_rpm is None:
        st.warning("Aero kuvvetleri azami devir girilmeden hiçbir hesaba girmez.")
    st.caption(f"Tasarım kimliği {d.identity[:12]} (içerik özeti; doğruluk göstermez).")
    if st.button("Geometriyi oluştur ve kontrol et", key="proto_build", type="primary", disabled=bool(errors),
                 help="Katılar, tam katlanma açıklığı, hizalama, kütle, yükler ve basılabilirlik (≈ 20 s)."):
        st.session_state[_BUILD] = _build(d)
    res = st.session_state.get(_BUILD)
    if res is None:
        st.info("Henüz geometri oluşturulmadı: girdileri ayarlayıp düğmeyle başlatın.")
    elif res["identity"] != d.identity:
        st.warning(f"Girdiler değişti: son oluşturulan geometri (kimlik {res['identity'][:8]}) güncel değil. Görünümler ve "
                   "indirmeler gizlendi; yeniden oluşturun.")
    elif "error" in res:
        st.error("Geometri oluşturulamadı veya kontrol edilemedi: " + res["error"])
    else:
        _results(res["result"])
    _exploration(root, d, errors)
    _measurement(root, d0)
    _clevis(root)
    _full_rotor(root)
    _real_profile(root)
    _rotor_loads(root)
    _seat_retention(root)
    _printed_pin(root)
