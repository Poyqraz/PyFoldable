"""Corrections to the earlier full-rotor record, as a file beside it (the record itself is not rewritten).

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/corrections.py

Reads ``full_rotor_20261202/candidates/B-h231-interface/candidate.json`` (unchanged), the control run of the same
candidate here (``candidates/B-h231-interface/``: solids, fold, play, contact summary) and the real-profile records,
and writes ``full_rotor_20261202/candidates/B-h231-interface/candidate_corrections.json``. Each entry says what the
earlier record stated, what is the case, and where the evidence is. The Prototip page shows ``what`` next to the
earlier record.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
OLD = HERE.parent / "full_rotor_20261202" / "candidates" / "B-h231-interface"

old = json.loads((OLD / "candidate.json").read_text(encoding="utf-8"))
ctl = json.loads((HERE / "candidates/B-h231-interface/candidate.json").read_text(encoding="utf-8"))
fe_path = HERE / "candidates/B-h231-interface/fe_summary.json"
fe = json.loads(fe_path.read_text(encoding="utf-8")) if fe_path.exists() else None
study = json.loads((HERE / "families_source.json").read_text(encoding="utf-8"))
ref = HERE / "process_reference_ct4" / "toolpath_inspection.json"

a, sc = old["aero"], old["screening"]
ratio = sc["ratio_to_equal_thrust_rpm"]
play, reach, sw = ctl["play"], ctl["rotor_reach"], ctl["sweep"]
earlier = play.get("earlier_pose_set_at_open_pose", {})
dist, lump = a["moment_about_pin_distributed_nmm"], a["moment_about_pin_lumped_nmm"]
out = []


def add(finding, what, earlier_record, now, evidence):
    out.append({"finding": finding, "what": what, "earlier_record": earlier_record, "now": now, "evidence": evidence})


add("aero scope",
    f"Eşit itki noktası ({a['rpm']:.0f} dev/dk, {a['rotor_power_w']:.1f} W, {a['rotor_torque_nm']:.3f} N·m) katlanmayan şablon ana kanadınındır; "
    "kalınlaştırılmış, aralıklı mafsallı rotorun aerodinamik çözümü değildir.",
    "the 'aero' block of the candidate record, computed on the unchanged parent design with the parent's polars",
    "parent-reference performance; an actual-candidate solution (the joint zone's own sections, its own speed, a bound for what is not "
    "modelled) exists only for the source-derived candidates of real_profile_20261202",
    "full_rotor_20261202/tools/candidate.py (rf.similar_polars(d, ...), aero.run_point(d, ...)); real_profile_20261202/tools/candidate.py stage_aero")
add("fold coverage",
    f"Katlanma kaydı her şeyi {sw['clear_to_deg']:.0f}°'ye kadar göstermiyordu: diğer rotor gövdeleri 5° adımla 95°'ye, iki kanat birlikte "
    "yalnız 30/60/96°'de denenmişti. Yeni denetim: kendi iç kanat 1° adımla (uç 0,25°), rotorun geri kalanı her açı için erişim testiyle.",
    {"own_inner_blade": "1 deg steps", "other_bodies_step_deg": 5.0, "other_bodies_last_pose_deg": max(abs(r[0]) for r in old["rotor_sweep"]["rows"]),
     "both_folded_at_deg": [r[0] for r in old["both_folded"]["rows"]], "play_angles_deg": old["path_check"]["angles_deg"]},
    {"nominal_clear_to_deg": sw["clear_to_deg"], "stop_engages": sw["stop_engages"], "reach_mm": reach["reach_mm"],
     "play_allowance_mm": reach["play_allowance_mm"], "bodies": reach["bodies"], "within_reach": reach["within_reach"],
     "basis": reach["basis"], "played_travel": play.get("played_travel")},
    "real_profile_20261202/candidates/B-h231-interface/candidate.json (sweep, rotor_reach, play); pyfoldable/prototype/clevis_motion.py")
kinds = earlier.get("by_contact") or {}
touched = earlier.get("bodies_touched") or sorted({b for v in (earlier.get("by_pose") or {}).values() for b in v})
only_stop = bool(kinds) and all(k.startswith("stop tail on its wall") for k in kinds) and touched == ["inner"]
mid = play["fits"]["printed Ø4.8"]
add("pin clearance and the open-pose overlaps",
    "Boşluk denetiminde basılı Ø4,8 pim delik merkezinde sabit tutulmuş, kayma ise metal pimin anma boşluğuyla (0,2 mm) verilmişti; "
    f"Ø4,8 pimde arayüz başına radyal boşluk {mid['radial_clearance_per_interface_mm']:.1f} mm, dış kanadın kayması {mid['tongue_in_plane_float_mm']:.1f} mm'dir. "
    f"Açık pozdaki {earlier.get('overlapping')} örtüşme temas ettiği gövdeye ve yere göre sınıflandı: "
    + ("tamamı iç gövdede, stop yüzeyindedir; pime veya klipse değen yoktur." if only_stop else
       "; ".join(f"{v} × {k}" for k, v in kinds.items()) + f" (değilen gövdeler: {', '.join(touched)})."),
    {"radial_float_reported_mm": old["play"]["radial_float_mm"], "poses": old["path_check"]["poses"], "blocked": len(old["path_check"]["blocked"])},
    {"fits": play["fits"], "overlaps_by_contact": earlier.get("by_contact"), "in_plane_reach": play["in_plane_reach"]["per_pin_mm"],
     "seated_angle_shift_deg": play["seated_angle_shift_deg"],
     "bodies_touched": touched, "all_on_the_stop": only_stop},
    "real_profile_20261202/candidates/B-h231-interface/candidate.json (play.earlier_pose_set_at_open_pose)")
entry = {"speed_ratio": ratio, "load_factor": ratio ** 2,
         "statement": "a hand row at exploratory allowables; a speed ratio r under centrifugal load is a load factor r squared"}
if fe:
    done = {r["label"]: r for r in fe["runs"] if r["converged"]}
    entry["contact_solution"] = {k: {"pin": r["pin"], "governing": r["governing"], "utilisation_with_safety_factor": r["utilisation_with_safety_factor"],
                                     "nodes": r["nodes"]} for k, r in done.items()}
    entry["mesh_study"] = {k: {"levels": v["levels"], "unresolved_levels": v["unresolved_levels"]} for k, v in fe["mesh_study"].items()}
    entry["unresolved_runs"] = fe["unresolved"]["runs"]
steel = {r["label"]: r["utilisation_with_safety_factor"] for r in (fe or {"runs": []})["runs"] if r.get("converged") and r["pin"]["material"] == "steel"}
ref_case = steel.get("combined")
tab = next((r["applied"]["couple_about_chord_axis_nmm"] for r in (fe or {"runs": []})["runs"] if r["label"] == "combined" and r.get("applied")), None)
own = abs(fe["reference_loads"]["pin_couple_nmm"]) if fe else None
add("screening value",
    f"{sc['rpm_screening_centrifugal']:.0f} dev/dk elle tarama değeri ana kanat devrinin {ratio:.2f} katıdır; bu, merkezkaç yükünde {ratio ** 2:.2f} kat "
    "demektir ve doğrulanmış bir pay değildir."
    + ("" if ref_case is None else f" Adayın kendi numunesinin temas çözümünde (metal pim, kendi merkezkaç yükü, birleşik durum) güvenlik katsayılı "
       f"kullanım oranı {ref_case:.2f}; metal pimli bütün koşularda {min(steel.values()):.2f} ile {max(steel.values()):.2f} arasında (keşif malzeme değerleri)."
       + ("" if tab is None or abs(tab - own) <= 0.05 * own else f" Bu birleşik koşularda kord ekseni etrafında {tab:.0f} N·mm uygulanmıştır (adayın kendi değeri "
          f"{own:.0f} N·mm): pim ekseni boyunca kuvvet yük tablasına eklenmişti; düzeltilmiş yükle yeniden koşulmadı.")),
    {"governing_row": sc["governing_row"], "rpm_screening_centrifugal": sc["rpm_screening_centrifugal"], "ratio": ratio}, entry,
    "real_profile_20261202/candidates/B-h231-interface/fe_summary.json")
add("load condensation",
    "Aero yükü pime tek noktadan aktarılmıştı: sürükleme de itki merkezine konmuş, kesitin kord boyunca yeri ve yunuslama momenti alınmamıştı. "
    "Kaynak-türevi adaylarda yük artık tam kuvvet ve moment bileşkesiyle taşınıyor; bu şablon kontrol adayı önceki merkezkaç yük setini korur.",
    {"moment_distributed_nmm": dist, "moment_lumped_nmm": lump, "difference_nmm": [x - y for x, y in zip(dist, lump)],
     "thrust_radius_mm": a["thrust_radius_mm"], "drag_radius_mm": a["drag_radius_mm"]},
    "rotor_family.outer_aero_resultant: every annulus at the quarter-chord point of its stacked section with its pitching moment; "
    "clevis.loads(aero_force_n=, aero_moment_nmm=) returns the pin couple about the chord and span axes and the equilibrium residuals. The couple "
    "about the span axis cannot be applied by the specimen's load tab and stays unresolved in the contact model",
    "pyfoldable/prototype/rotor_family.py, clevis.py; tests/prototype/test_rotor_family.py, test_clevis_motion.py")
src_b = [c for c in study["candidates"] if c.get("family") == "B" and abs(c["hinge_fraction"] - 0.70) < 1e-6 and not c.get("reasons")
         and not c.get("reasons_load")]
add("surface benefit",
    f"{old['surface']['smooth_deviation_mm']:.2f} mm yüzey sapması %12 kalınlıktaki şablon kesitle bulunmuştu. Kaynak kanat %8 kalınlıktadır; aynı "
    "boyda ve aynı mafsal konumunda sapma "
    + (f"{min(c['smooth_deviation_mm'] for c in src_b):.1f}–{max(c['smooth_deviation_mm'] for c in src_b):.1f} mm aralığındadır." if src_b else "yeniden hesaplanmalıdır."),
    {"smooth_deviation_mm": old["surface"]["smooth_deviation_mm"], "max_thickness_ratio": old["surface"]["max_thickness_ratio"], "baseline": "NACA2412 template blade"},
    {"baseline": "printable source-derived blade of the same size", "candidates_inside_bounds": len(src_b)},
    "real_profile_20261202/families_source.json")
if ref.exists():
    d1 = json.loads(ref.read_text(encoding="utf-8"))
    add("slicer handoff",
        "Önceki teslimde kayıtlı dilimleyici projesi ve G-kodu yoktu (yalnız yok sayılan klasöre atıf vardı); ince yanak kenarlarının bir "
        "bölümü Arachne ile de basılmıyor ve yerleri saptanmamıştı.",
        "projects under the git-ignored outputs/manufacturing/; '100 of 120' intervals quoted without locating the rest",
        "two saved Bambu Studio projects with settings, placements and G-code, reopened by the slicer with no differing setting; every "
        "uncovered thin interval located and classified; the stop-bearing flank, hole roofs, cheek edges and the pin plate inspected",
        "real_profile_20261202/process_reference_ct4/ (PROCESS_REFERENCE.md, reopen_check.json, toolpath_inspection.json, manifest.json)")
doc = {"kind": "pyfoldable.prototype.record_corrections/1", "applies_to": {"file": "candidate.json", "name": old["name"], "identity": old["identity"]},
       "note": "the earlier record is evidence of what was computed then and is not rewritten; these entries correct how it may be read",
       "physical_qualification": False, "corrections": out}
(OLD / "candidate_corrections.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
print("corrections", len(out), [c["finding"] for c in out], "| isfinite ratio", math.isfinite(ratio))
