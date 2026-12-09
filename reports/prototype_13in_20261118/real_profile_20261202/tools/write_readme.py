"""README.md of this record: every table is read from the JSON records here; the sentences between them are authored
and were checked against those records when written (a sentence that depends on a record says which).

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/write_readme.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
src = json.loads((HERE / "source_geometry.json").read_text(encoding="utf-8"))
study = json.loads((HERE / "families_source.json").read_text(encoding="utf-8"))
every = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "candidates").glob("*/candidate.json"))}
cands = {n: c for n, c in every.items() if "build_failure" not in c}            # built as valid solids
failed = {n: c for n, c in every.items() if "build_failure" in c}
fes = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "candidates").glob("*/fe_summary.json"))}
insp = json.loads((HERE / "process_reference_ct4/toolpath_inspection.json").read_text(encoding="utf-8"))
reopen = json.loads((HERE / "process_reference_ct4/reopen_check.json").read_text(encoding="utf-8"))
L = []
w = L.append
PRIVATE_SIZE = "private (a source-derived rotor's folded size gives the chord at the hinge back)"        # the control's is first-party and shown


def is_control(n):
    return "template" in every[n]["identity"]["basis"]


def fe_kind(n):
    return "template control, centrifugal load of the earlier study, no aerodynamic load" if is_control(n) else "source-derived candidate, complete resultant"


def f(x, n=1):
    return "n/a" if x is None else f"{x:.{n}f}"


def pt(p):
    return "not covered" if not p or p.get("status") != "ok" else f"{p['rpm']:.0f} rpm, {p['power_w']:.1f} W, {p['torque_nm']:.3f} N·m"


def table(head, rows):
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for r in rows:
        w("| " + " | ".join(str(x) for x in r) + " |")
    w("")


s, z = src["source"], src["check_against_file"]["zones"]
k = next(i for i, t in enumerate(study["targets"]) if [t["speed_m_s"], t["reference_rpm"]] == study["ranges"]["screen_at"])
tgt = study["targets"]
w("# Real-profile folding rotor: source-derived blade, coupled candidates, contact solutions (2026-12-03)")
w("")
w("Continuation of `full_rotor_20261202/` from commit `e1d480e`. It reproduces seven review findings on that record, rebuilds the study on a")
w("blade reconstructed from the owner's genuine PE0 file, couples the aerodynamics and the loads to the actual candidates, and prepares a")
w("reproducible slicer reference. **Physical qualification is false for everything here.** Nothing was printed, measured, spun, sent or")
w("bought for this record. Speeds are comparison points; none is a permitted speed.")
w("")
w("Kept apart throughout: **source geometry** (section 2) · **parent-reference performance** (the nonfolding blade, section 3) · **actual-")
w("candidate performance** (section 5) · **CAD motion** (section 6) · **FE screening** (section 7) · **slicer evidence** (section 8) ·")
w("**physical measurements** (none). Issued CT4 geometry, the kits, the earlier records and the CT4 print observation are unchanged.")
w("")
w("## 1. The seven findings")
w("")
table(["#", "Finding", "Verdict", "What was done", "Evidence"], [
    [1, "Parent-rotor results attached to the modified candidate", "confirmed", "the earlier numbers are named parent-reference; candidates here get their own sections, speed and a bound", "`../full_rotor_20261202/candidates/B-h231-interface/candidate_corrections.json`; section 5"],
    [2, "The real-source blade was not reconstructed", "confirmed", "reconstructed from the PE0 table with E63 (UIUC) and NACA 4412 (the file's own equivalence note)", "`source_geometry.json`; section 2"],
    [3, "Fold claim exceeds the sampled coverage", "confirmed", "own inner blade at 1° with the end refined; the rest of the rotor by a reach test that holds for every angle pair", "section 6"],
    [4, "Play and hardware configurations not reconciled", "confirmed", "fit by named pin, two interfaces together, pin moved with the pose; the 18 open-pose overlaps classified", "section 6"],
    [5, "No candidate-specific contact solution", "confirmed", "contact solutions of the candidates' own specimens at their own reference loads: "
     + ("; ".join(f"`{n}` ({fe_kind(n)}; {sum(r['converged'] for r in fe['runs'])} of {len(fe['runs'])} runs converged)" for n, fe in fes.items()) or "none yet")
     + ". Candidates not listed have hand rows only", "section 7"],
    [6, "Load condensation incomplete", "confirmed", "complete force and moment resultant, pitching moment included, for the source-derived candidates (the template control keeps the earlier centrifugal load set); torsion kept and named as not applicable to the specimen tab", "section 5"],
    [7, "No saved slicer project in the delivery; thin edges not all printed", "confirmed", "two reopenable projects; every uncovered thin interval located and classified", "section 8"]])
w("## 2. Source geometry")
w("")
table(["Item", "Value"], [
    ["File", f"{s['file']}; SHA-256 `{s['sha256']}`; {s['title']}, {s['version']}, simulation date {s['simulation_date']}; {s['stations_in_file']} stations"],
    ["Declared", f"{s['declared']['blades']} blades; RADIUS {s['declared']['radius_in']} in, last station {s['declared']['last_station_in']} in; hub {s['declared']['hub_radius_in']} in, hub transition {s['declared']['hub_transition_in']} in"],
    ["Sections declared", "; ".join(f"{x['id']} at r/R {x['transition_r_over_R']}" for x in s["declared"]["sections"]) + "; notes: " + " / ".join(s["declared"]["notes"])],
    ["First section", f"{src['sections_used']['first']['id']}: {src['sections_used']['first']['source']} (file SHA-256 `{src['sections_used']['first']['file_sha256'][:16]}…`; kept outside the repository)"],
    ["Second section", f"{src['sections_used']['second']['id']} from the project catalog: {src['sections_used']['second']['note']}"],
    ["Radial reference", src["conventions"]["radial_reference"]],
    ["Chord, twist", src["conventions"]["chord_and_twist"]],
    ["Stacking", src["conventions"]["stacking"]],
    ["Thickness", src["conventions"]["thickness_rule"]],
    ["Blend", src["conventions"]["blend_law"]],
    ["Span used", f"r/R {src['conventions']['span_used_r_over_R'][0]} to {src['conventions']['span_used_r_over_R'][1]}"]])
w("Check against the file's own columns (reconstruction without any print change; `source_geometry.json: check_against_file`):")
w("")
table(["Zone", "Stations", "Max thickness error [mm]", "Area ratio (ours / file)", "Top-surface height error [mm], camber kept", "the same, every ordinate scaled"],
      [[n, v["max_thickness_error_mm"]["stations"], f"{v['max_thickness_error_mm']['min']:+.4f} to {v['max_thickness_error_mm']['max']:+.4f}",
        f"{v['area_ratio']['min']:.2f} to {v['area_ratio']['max']:.2f}", f"{v['zhigh_error_mm']['min']:+.2f} to {v['zhigh_error_mm']['max']:+.2f} (mean {v['zhigh_error_mm']['mean']:+.2f})",
        f"{v['zhigh_error_camber_scaled_mm']['min']:+.2f} to {v['zhigh_error_camber_scaled_mm']['max']:+.2f} (mean {v['zhigh_error_camber_scaled_mm']['mean']:+.2f})"]
       for n, v in z.items() if v["max_thickness_error_mm"]])
w(src["check_reading"][0].upper() + src["check_reading"][1:] + ". **The result is an equivalent-section reconstruction on the vendor's planform, not the")
w("manufacturer's CAD.** The station table, section coordinates derived from it, polar tables and solids are private (`outputs/private/source/`).")
w("")
d = src["against_project_template_13in_0p20_to_0p98R"]
w(f"Against the project template at 13 inches (r/R 0.20 to 0.98): chord ratio {d['chord_ratio'][0]} to {d['chord_ratio'][1]}, twist difference")
w(f"{d['twist_difference_deg'][0]:+} to {d['twist_difference_deg'][1]:+} deg, thickness ratio {d['thickness_ratio_source'][0]} to {d['thickness_ratio_source'][1]} against {d['thickness_ratio_template']},")
w(f"quarter-chord line x {d['quarter_chord_x_mm'][0]} to {d['quarter_chord_x_mm'][1]} mm (swept back toward the tip) and z {d['quarter_chord_z_mm'][0]} to {d['quarter_chord_z_mm'][1]} mm (the mid-surface")
w("drops along the span). Both matter for the joint: section 4.")
w("")
pr = src["baselines"]["printable"]
w("**Baselines.** `src-asis`: the reconstruction at its own size, no print change. Printable parent, one per rotor size, with these")
w("manufacturing changes: " + "; ".join(pr["manufacturing_changes"]) + ". " + pr["note"][0].upper() + pr["note"][1:] + ".")
w("")
table(["Diameter [mm]", "Span thickened to the floor", "Span with the edge below 0.8 mm", "Thickness at the tip station (× source)", "Edge at the tip station [mm]"],
      [[f(x["diameter_mm"]), f"{100 * x['span_fraction_thickened_to_floor']:.0f} %", f"{100 * x['span_fraction_edge_below_rule']:.0f} %", f(x["thickness_gain_at_tip_station"], 2),
        f(x["edge_mm_at_tip_station"], 2)] for x in pr["sizes"]])
w("## 3. Parent-reference performance (nonfolding blades)")
w("")
pol = study["polars"]
w(f"Strip-theory BEM (the project's rotor route) on 2-D XFOIL polars of the reconstructed sections at their own Reynolds and Mach numbers:")
w(f"{pol['families']} section families, {pol['complete_cells']} of {pol['planned_cells']} cells complete (a cell with one unsolved angle is dropped whole; nothing is")
w(f"repaired), angles {pol['settings']['alpha_deg'][0]} to {pol['settings']['alpha_deg'][-1]} deg, Reynolds {pol['settings']['reynolds'][0]:.0f} to {pol['settings']['reynolds'][-1]:.0f}, anchors at r/R")
w(f"{', '.join(str(x) for x in pol['anchors_r_over_R'])}. The model's span is r/R {study['aero_span_r_over_R'][0]} to {study['aero_span_r_over_R'][1]}: {study['aero_root_cutout']}.")
w("Bounds are errors: a rotor state outside the data is **not covered**, which is missing coverage, not failed performance. Sweep and rake are not")
w("in the strip model. Two earlier polar attempts are kept privately and not used: the rotor route's -6…12° grid on sections resampled with")
w("straight lines (950 of 1920 cells lost), and the same sections with narrower grids; the cause was a faceted leading edge (0.4 % of the chord")
w("cut off the nose by linear resampling of a 30-point table), removed by `source_blade.smooth_profile`.")
w("")
w("Common thrust and forward speed; the thrusts are those the 13-inch template reference gave in the earlier study, kept as provisional")
w("comparison points (not an aircraft requirement). Each cell: speed, shaft power, shaft torque.")
w("")
head = ["Rotor", "D [mm]"] + [f"{t['thrust_n']:.2f} N at {t['speed_m_s']:.0f} m/s" for t in tgt]
rows = [["13 in, source as it is", f(src["baselines"]["src-asis"]["diameter_mm"])] + [pt(r) for r in study["source_as_is_13in"]]]
for p in study["parents"]:
    if p.get("polar_set"):
        rows.append(["printable parent", f(p["diameter_mm"])] + [pt(r) for r in p["equal_thrust"]])
table(head, rows)
nopol = [f(p["diameter_mm"]) for p in study["parents"] if not p.get("polar_set")]
if nopol:
    w(f"No polar set was generated for the D-family sizes {', '.join(nopol)} mm: nothing is computed for them (missing coverage, not a result).")
    w("")
ref13 = next(p for p in study["parents"] if abs(p["diameter_mm"] - 330.2) < 0.1)["equal_thrust"][k]
refB = next(p for p in study["parents"] if abs(p["diameter_mm"] - 660.4) < 0.1)["equal_thrust"][k]
if ref13.get("status") == "ok" and refB.get("status") == "ok":
    w(f"At {tgt[k]['thrust_n']:.2f} N and {tgt[k]['speed_m_s']:.0f} m/s the 660.4 mm parent needs {refB['power_w'] / ref13['power_w']:.2f} times the power of the 330.2 mm printable parent and")
    w(f"{refB['torque_nm'] / ref13['torque_nm']:.2f} times its torque at {refB['rpm'] / ref13['rpm']:.2f} times its speed. **Adjustable speed does not establish adequate motor torque, power or")
    w("installation clearance; no motor is known.**")
w("")
w("Hover (static thrust at the same thrusts) is **not covered** for any size: with the blade's fixed pitch the inboard sections run beyond the")
w("10° end of the attached-flow polars. No hover number is given and none is extrapolated. The ranking by power at the forward-flight points is")
w("stable across the covered points (larger rotors need slightly less power and proportionally more torque); it is not a hover ranking.")
w("")
w("## 4. Joint screening on the source blade")
w("")
rng = study["ranges"]
allc = study["candidates"]
inside = [c for c in allc if not c.get("reasons") and not c.get("reasons_load")]
w(f"{len(allc)} candidates: every A, B and C size over hinge fractions {rng['hinge_fractions'][0]} to {rng['hinge_fractions'][-1]}, two D sizes, {len(rng['stacks_pin_tongue_cheek_mm'])} stacks")
w(f"(pin, tongue, cheek) and {len(rng['variants_fold_pin_fraction_lap_over_chord'])} arrangements (fold direction, pin place on the chord, lap radius). {len(inside)} lie inside every bound,")
w(f"{sum(bool(c.get('nondominated')) for c in allc)} are nondominated on {', '.join(rng['nondominated_on'])}. No weighted score is used. Loads are at the **parent's**")
w("equal-thrust speed (the built candidates get their own in section 5).")
w("")
w("Three things the source blade changes, each measured here:")
w("")
w("- **Seating against fold travel.** The outer blade is swept back, so its centre of mass lies near 0.46 chord of the hinge section, where the")
w("  issued pin is (0.45 chord): the issued arrangement **unseats** on this blade (`fwd45-r61` rows). The centrifugal force seats the blade only")
w("  with the pin on the far side of that line from the fold, which moves the pin away from the fold-side edge and costs fold travel; a larger")
seat2 = [c["travel_deg"] for c in inside if c.get("seating_ratio", 0) >= 2]
w(f"  lap radius buys it back up to the 1.5-chord limit. Candidates inside every bound fold {min(c['travel_deg'] for c in inside):.0f} to {max(c['travel_deg'] for c in inside):.0f} degrees by the law")
w(f"  ({len(seat2)} of {len(inside)} with a seating lever at least twice the friction lever).")
w("- **A hinge couple.** The blade's mid-surface drops along the span, so the outer blade's centre of mass lies below the hinge plane and the")
w("  centrifugal force bends the joint about the chord axis even without thrust. It is charged to its two possible paths (through the pin, or by")
w("  face contact bending a cheek). The family screen admits a candidate on the lower of the two, a necessary condition and not a bound; both")
w("  are listed, the higher is an objective, and the built candidates of section 5 are charged the higher. Thin cheeks fail the face path.")
w("- **Thickening.** The source section is 8 % thick where the template was 12 %, so the same knuckle needs a larger thickening. A pin normal")
w("  to the blade's own mid-surface (`axis = \"blade_normal\"`, new) removes the part of it that came from the droop.")
w("")
why = {}
for c in allc:
    for r in c.get("reasons", []) + (c.get("reasons_load") or []):
        key = ("thickness ratio above 25 %" if "kalınlık oranı" in r else "blade part does not fit the bed" if "tablaya" in r else "centrifugal moment unseats the blade" if "stoptan" in r
               else "seating lever below the pin friction lever" if "oturma kolu" in r else "no fold or lap disc beyond 1.5 chords" if ("katlanma yok" in r or "bindirme" in r)
               else "hand utilisation above 1" if "kullanım oranı" in r else "no polar set for this size" if "polar seti" in r else "tab leaves less than the material around the hole" if "sekmesi" in r
               else "no equal-thrust speed inside the polar data")
        why[key] = why.get(key, 0) + 1
table(["Reason (a candidate can have several)", "Rows"], sorted(why.items(), key=lambda kv: -kv[1]))
w("Nondominated candidates inside every bound with a fold of at least 60° and a seating lever at least twice the friction lever, per size (best five")
w("by thickness ratio; the full table is `families_source.json`). Surface deviation is measured against the **printable source blade of the same")
w("size**, not against the template.")
w("")
rows = []
for D in sorted({round(c["diameter_mm"], 1) for c in inside}):
    g = sorted((c for c in inside if round(c["diameter_mm"], 1) == D and c.get("nondominated") and c["travel_deg"] >= 60 and c.get("seating_ratio", 0) >= 2),
               key=lambda c: c["thickness_order"])[:5]                  # the order by thickness ratio is public, the ratio is not
    for c in g:
        rows.append([f(D), c["candidate"], f(c["hinge_fraction"], 2), f(c["travel_deg"], 0), f(c["seating_ratio"], 1),
                     f(c["max_utilisation_metal_pin"], 2), f"{f(c.get('couple_pin_path_utilisation'), 2)} / {f(c.get('couple_face_path_utilisation'), 2)}", f(c["cf_force_n"], 0)])
table(["D [mm]", "Candidate", "h/R", "Fold [°]", "Seating / friction lever", "Hand utilisation (metal pin)",
       "Couple: pin path / face path", "Centrifugal force [N]"], rows)
w("The folded length over the diameter, the thickness ratio and the surface deviation were columns of this table until 2026-12-08. They are")
w("private now: the folded length gives the source blade's chord at the hinge back, and beside the published knuckle thickness the thickness")
w("ratio is that chord and the deviation is the blade's own thickness. The rows are still in the order of their thickness ratio, and the folded")
w("length and the thickness ratio remain criteria the nondominated set was formed on.")
w("")
rows = []
for D in sorted({round(c["diameter_mm"], 1) for c in inside}):
    g = [c for c in inside if round(c["diameter_mm"], 1) == D]
    up = [c["couple_path_upper_utilisation"] for c in g if c.get("couple_path_upper_utilisation") is not None]
    rows.append([f(D), len(g), sum(u <= 1.0 for u in up), sum(u <= 0.5 for u in up), f(min(up), 2) if up else "n/a"])
w("Both couple paths, per size, among the candidates inside every bound (the bound itself admits the lower path). A utilisation of 0.5 here is a")
w("load factor of 2 on a hand row, which the aerodynamic load and the contact solution then use up (sections 5 and 7):")
w("")
table(["D [mm]", "Inside every bound", "Higher couple path at most 1.0", "at most 0.5", "Lowest higher-path utilisation"], rows)
dfit = sum(1 for c in allc if c.get("family") == "D" and any("tablaya" in r for r in c.get("reasons", [])))
dall = sum(1 for c in allc if c.get("family") == "D")
w(f"Family D: {dall} rows, {dfit} of them eliminated because a blade part does not fit the declared 256 mm bed; none is inside every bound.")
w("")
w("## 5. Built candidates: their own sections, speed and loads")
w("")
w("`tools/candidate.py`. *Parent*: the nonfolding printable blade of the same size. *Candidate*: the same blade with the joint zone's own")
w("thickened sections and their own polars. *Allowance*: the knuckle's span gives no thrust and adds drag with an assumed coefficient of 1 on")
w("its thickness. It is an allowance for what is not modelled (slot openings, gaps, pin head, clip, local three-dimensional flow), with an")
w("assumed number in it: not a proven upper bound. Loads are taken at the candidate's own speed where its sections are covered, otherwise at")
w("the parent's, and the row says which.")
w("")
for n, c in failed.items():
    w(f"**`{n}` (D = {f(c['dimensions']['diameter_mm'])} mm) could not be built as valid solids**: {c['build_failure']['reason']}. The kernel loses the")
    w("tongue's tab where it is cut to the blade section; the build now refuses such a body instead of passing it (`clevis._inside` and the tab")
    w("check in `clevis.build`). No mass, load, fold or strength number is given for it; its parent's aerodynamics and its screening rows remain.")
    w("")
rows = []
for n, c in cands.items():
    a = c.get("aero")
    p = a["points"][k] if a else None
    m, su, dm = c["mass"], c.get("surface", {}), c["dimensions"]
    rows.append([f"`{n}`", c["identity"]["basis"], f(dm["diameter_mm"]), f(dm["hinge_radius_mm"]), f(m["rotor_g"]), f(m["outer_g"], 2), f"{m['rotor_polar_inertia_kg_m2']:.2e}",
                 pt(p["parent"]) if p else "template study (earlier record)", pt(p["candidate"]) if p else "none (control)", pt(p.get("bound")) if p else "none",
                 *((f(su.get("smooth_deviation_mm"), 2), f"{100 * su['max_thickness_ratio']:.0f} %") if su.get("max_thickness_ratio") else
                   ("private", "private") if su else ("n/a", "n/a"))])
table(["Candidate", "Blade", "D [mm]", "h [mm]", "Rotor [g]", "Outer blade [g]", "Polar inertia [kg·m²]", f"Parent at {tgt[k]['thrust_n']:.2f} N, {tgt[k]['speed_m_s']:.0f} m/s",
       "Candidate", "Allowance (knuckle span without thrust, Cd 1)", "Surface deviation [mm]", "Thickness ratio"], rows)
ms = {n: c["mass_sensitivity"] for n, c in cands.items() if c.get("mass_sensitivity")}
if ms:
    w("**Mass uncertainty of the reconstruction.** The file's own section areas over the outer blade's span are "
      + ", ".join(f"{v['outer_span_section_area_file_over_model']:.2f} (`{n}`)" for n, v in ms.items())
      + " times the printable model's. Where that ratio is above 1 the real blade would be heavier, and the centrifugal force, the seating moment and")
    w("the hinge couple below larger by about that factor. It is not applied to any number here.")
    w("")
rows = []
for n, c in cands.items():
    for lp, e in c["loads"].items():
        ld = e.get("with_aero") or e["centrifugal"]
        ar = e.get("aero_resultant") or {}
        rows.append([f"`{n}`", lp, f(e["rpm"], 0), f(e["centrifugal"]["cf_force_n"]), f(ld["pin_force_inplane_n"]), f(ld["pin_axial_force_n"], 2),
                     f"{f(ld.get('pin_couple_about_chord_nmm'), 0)} / {f(ld.get('pin_couple_about_span_nmm'), 0)}" if "pin_couple_about_chord_nmm" in ld else f(ld["pin_couple_nmm"], 0) + " (magnitude)",
                     f(ld["seating_moment_nmm"], 0) + (" seated" if ld["seated"] else " NOT seated"), f(ld.get("seating_over_friction"), 1),
                     f(ar.get("pitching_moment_nmm"), 1), "not computed (centrifugal load set of the earlier study)" if "equilibrium_residual_moment_nmm" not in ld else f"{ld['equilibrium_residual_moment_nmm']:.1e}"])
table(["Candidate", "Load point", "Speed [rpm]", "Centrifugal force [N]", "Pin force [N]", "Along the pin [N]", "Pin couple about chord / span [N·mm]", "Seating moment [N·mm]",
       "Seating / friction moment", "Pitching moment in the resultant [N·mm]", "Moment transfer check about the shaft origin [N·mm]"], rows)
w("Aerodynamic loads enter as a complete force and moment about the pin point (`rotor_family.outer_aero_resultant`): each annulus at the")
w("quarter-chord point of its stacked section, with its pitching moment. The couple about the span axis is the torsion of the blade in its joint;")
w("it is carried in the load set and **cannot be applied by the specimen's single load tab**, so it is in no contact case (unresolved). The")
w("transfer check recomputes the moments about the shaft origin from the same forces: it shows the resultant was moved to the pin point")
w("consistently, not that the aerodynamic resultant itself (its sign, its centre) is right. The pin force closes the force balance by construction.")
w("")
rows = []
for n, c in cands.items():
    sc = c["screening"]
    for case in ("centrifugal", "with_aero"):
        g = sc.get(case)
        if g and "status" in g:
            rows.append([f"`{n}`", sc["load_point"], case.replace("_", " "), g["status"], "", "", "", ""])
        elif g:
            cp = g.get("couple_paths", {})
            rows.append([f"`{n}`", sc["load_point"], case.replace("_", " "), f"{g['printed_bodies']['row']} {f(g['printed_bodies']['utilisation'], 2)}",
                         f"{g['metal_pin_joint']['row']} {f(g['metal_pin_joint']['utilisation'], 2)}", f"{g['printed_pin']['row']} {f(g['printed_pin']['utilisation'], 2)}",
                         " / ".join(f(cp[x]["utilisation"], 2) for x in ("bearing_cheeks", "cheek_root")) if cp else "n/a",
                         f"{f(g.get('load_factor_to_hand_limit'), 2)} (speed × {f(g.get('speed_ratio_to_hand_limit'), 2)})" if "load_factor_to_hand_limit" in g else ""])
table(["Candidate", "Load point", "Case", "Printed bodies: row, utilisation", "Joint with a metal pin", "Printed pin", "Couple: pin path / face path", "Load factor to the hand limit"], rows)
w("Hand rows with exploratory allowables and the design's safety factor of 2. The hinge couple is charged to the higher of its two paths (both")
w("are listed). A load factor is not a verified reserve: section 7 is the check.")
w("")
rows = []
for n, c in cands.items():
    for lp, r in (c.get("root") or {}).items():
        for st_ in r["stations"]:
            rows.append([f"`{n}`", lp, st_["where"], f(st_["centrifugal_force_n"]), f(st_["flap_moment_nmm"], 0), f(st_["combined_mpa"], 1), f(st_["utilisation_in_plane"], 2), f(st_["utilisation_across_layers"], 2)])
if rows:
    table(["Candidate", "Load point", "Station", "Centrifugal force [N]", "Flap moment [N·mm]", "Combined stress [MPa]", "Utilisation, in the layer plane", "across the layers"], rows)
    w("Root and blend-zone stations by hand (rigid blade, peak fibre stresses added). The hub is a placeholder cylinder with a placeholder bore: no")
    w("motor interface is declared, and the hub itself is not assessed.")
    w("")
w("## 6. Motion")
w("")
w("`pyfoldable/prototype/clevis_motion.py`. Nominal fold: the full blades at 1° with the first blocked pose refined to 0.25° (an unresolved pose")
w("is blocked). Rest of the rotor: every point of the outer blade stays within its reach of the pin point at any fold angle; a body further away")
w("than reach plus play is out of reach at every angle, and the two outer blades cannot meet at any pair of angles when their pin points are more")
near = {n: c["rotor_reach"]["within_reach"] for n, c in cands.items() if (c.get("rotor_reach") or {}).get("within_reach")}
w("than twice that apart. The play allowance takes the in-plane float of the loosest printed pin, the axial gap and a tilt bounded from the")
w("faces (twice the axial gap over the smallest width of the tongue's footprint). Rigid bodies, nominal geometry. Bodies within reach are swept: "
  + ("; ".join(f"`{n}`: {', '.join(v)}" for n, v in near.items()) if near else "none is within reach for any candidate here") + ".")
w("")
rows = []
for n, c in cands.items():
    sw, rr, env = c.get("sweep"), c.get("rotor_reach"), c.get("folded_envelope_solids")
    if not sw:
        rows.append([f"`{n}`", "fold stage not run", "", "", "", "", "", ""])
        continue
    tr = (c.get("play") or {}).get("played_travel")
    none = "**failed**: the shortened joint of the played checks did not build as valid solids" if c.get("play_failure") else "play stage not run"
    per = (tr or {}).get("per_pose_deg") or {}
    face ={p_: v for p_, v in per.items() if not p_.startswith("in-plane") and p_ != "nominal"}
    inpl = {p_: v for p_, v in per.items() if p_.startswith("in-plane")}

    def low(g_):
        if not g_:
            return "not sampled"
        if any(v is None for v in g_.values()):
            return "unresolved"
        p_ = min(g_, key=g_.get)
        return f"{f(g_[p_], 2)}° ({p_})"
    rows.append([f"`{n}`", f"{f(sw['clear_to_deg'], 2)}° (law {f(sw['law_travel_deg'], 1)}°)", "yes" if sw["stop_engages"] else "NO", str(sw["failed_poses_deg"] or "none"),
                 "all out of reach" if rr and not rr["within_reach"] else "within reach: " + ", ".join(rr["within_reach"]) if rr else "n/a",
                 none if tr is None else low(face), none if tr is None else low(inpl),
                 "n/a" if not env else PRIVATE_SIZE if "length_mm" not in env else
                 f"{f(env['length_mm'], 0)} × {f(env['width_mm'], 0)} × {f(env['height_mm'], 0)} mm; length {100 * env['length_over_deployed']:.0f} % of D"])
table(["Candidate", "Nominal free fold", "Stop engages", "Unresolved poses", "Hub, opposite blade, opposite pin and clip", "Rocked or shifted between the cheeks: clear to",
       "With the loosest printed pin's in-plane float (alone and, where followed, combined with a face state): no contact up to",
       "Folded envelope (solids)"], rows)
w("The two play columns are **sampled poses, not a proof**: nine face-bounded states (axial float, rocking about each axis, the two all-sign")
w("corners) and the in-plane float in eight directions, at angles 15° apart with the last degrees at 1°. For the two source-derived 660 mm")
w("candidates (play stage of 2026-12-03) every face state is also combined with every in-plane direction, 81 poses in all, the named pin moved")
w("with the pose and the float carried at the share the solids leave clear, from the seated pose through the fold; a state that could not be")
w("resolved stays listed in the candidate's record. For the control and the 471.7 mm candidate the earlier play record stands: the in-plane")
w("and the face states sampled separately, never combined. A contact of an in-plane pose before the end of the fold is inside the joint: the")
w("joint's own clearances allow less float there than that pin has (the reachable-float tables below give the amount), which the solids cannot")
w("tell from rubbing or binding.")
w("")
for n, c in cands.items():
    pl = c.get("play")
    if not pl:
        continue
    w(f"**`{n}`: fit of each pin and what the solids allow.** In-plane float is the two interfaces together (pin in the cheek holes, tongue hole on")
    w("the pin), with the pin moved by half of it. The seated blade cannot take a float that turns its tail into the stop wall; it seats turned instead.")
    w("")
    reach = pl["in_plane_reach"]["per_pin_mm"]
    angles = list(next(iter(reach.values())).keys())
    table(["Pin", "Radial clearance per interface [mm]", "In-plane float [mm]", "Seated open angle shift [°]"] + [f"Reachable float at {a}° fold: min to max over 8 directions [mm]" for a in angles],
          [[p, f(v["radial_clearance_per_interface_mm"], 2), f(v["tongue_in_plane_float_mm"], 2), f(pl["seated_angle_shift_deg"][p], 2)]
           + [f"{min(reach[p][a].values()):.2f} to {max(reach[p][a].values()):.2f}" for a in angles] for p, v in pl["fits"].items()])
    lim = {}
    for a, rws in pl["in_plane_reach"]["by_fold_deg"].items():
        for d_, v in rws.items():
            if v.get("limited_by"):
                lim[v["limited_by"]] = lim.get(v["limited_by"], 0) + 1
    w("Limits met (direction-angle pairs): " + ("; ".join(f"{k_}: {v}" for k_, v in lim.items()) or "none") + ". Blocked played poses: "
      + ("; ".join(f"{p} at {v['blocked_at_deg']}°" for p, v in pl["path"]["blocked"].items()) or "none") + ".")
    e = pl.get("earlier_pose_set_at_open_pose")
    if e:
        w(f"The earlier record's pose set at the open pose ({e['poses']} poses, {e['overlapping']} overlapping; {e['pin_modelled']}, float {e['float_applied_mm']} mm): "
          + "; ".join(f"{v} × {k_}" for k_, v in e["by_contact"].items()) + ". None is on the pin or the clip.")
    w("")
w("## 7. Contact solutions of the candidates' own specimens")
w("")
w("`tools/specimen.py`, `tools/fe_candidate.py`, `tools/fe_summary.py`. The model, mesher, contact definition, supports and convergence rule are")
w("those of the second CT4 contact model, unchanged; geometry, reference loads and pins are the candidate's own. **No CT4 load step, allowable")
w("force or result is used.** Stiffness is isotropic; stresses are read in the print-derived material axes of each body: a material-axis")
w("screening, not a validated orthotropic print model. Allowables 40 MPa in the layer plane and 20 MPa across the layers are exploratory.")
w("")
for n, fe in fes.items():
    rc = fe["reference_loads"]
    w(f"**`{n}`** (specimen `{str(fe.get('specimen_sha256'))[:12]}`): reference loads at {rc['load_point']} ({f(rc['rpm'], 0)} rpm): pin force {f(rc['pin_force_n'])} N, seating")
    w(f"moment {f(rc['seating_moment_nmm'], 0)} N·mm, couple about the chord axis {f(rc['pin_couple_nmm'], 0)} N·mm, along the pin {f(rc['pin_axial_force_n'], 2)} N; couple about the span axis")
    span = rc.get("pin_couple_about_span_nmm_not_applied")
    w("not computed in the template study and not applied." if span is None else f"{f(span, 0)} N·mm not applied.")
    own = abs(rc["pin_couple_nmm"])                    # what the tab really applied about the chord axis in the combined runs
    off = {ok: sorted({round(r["applied"]["couple_about_chord_axis_nmm"]) for r in fe["runs"] if r.get("applied") and "combined" in r["label"]
                       and r["converged"] is ok and abs(r["applied"]["couple_about_chord_axis_nmm"] - own) > 0.05 * own}) for ok in (True, False)}
    if off[True]:
        w(f"**The solved combined runs of this record applied {', '.join(map(str, off[True]))} N·mm about the chord axis, not the candidate's own {own:.0f} N·mm**:")
        w("the force along the pin was added at the load tab, where it acts with the tab's lever. The set was **not rerun** at the corrected load, and")
        w("which way that moves each zone is not known. Its mesh and sensitivity comparisons share that one load.")
    else:
        w("In the solved combined runs the tab applies the own couple about the chord axis; the own force along the pin is not applied separately.")
    if off[False]:
        w(f"Unresolved combined runs were attempted with {', '.join(map(str, off[False]))} N·mm about the chord axis (the earlier load realisation) and were not repeated.")
    w("")
    table(["Case", "Pin", "Nodes", "Converged", "Governing criterion", "Stress / exploratory allowable [MPa]", "Utilisation with safety factor", "Zone", "Pin-tongue contact pressure [MPa]"],
          [[r["label"], f"{r['pin']['material']} Ø{r['pin']['diameter_mm']:g}" if r.get("pin") else "n/a", r.get("nodes") or "n/a", "yes" if r["converged"] else "NO: " + (r.get("error") or "not converged")[:70],
            (r["governing"]["criterion"].replace("_", " ") + (" (printed bodies only; pin: no verdict)" if r.get("printed_pin") else "")) if r.get("governing") else "", f"{f(r['governing']['mpa'])} / {r['governing']['allowable_mpa']:g}" if r.get("governing") else "",
            f(r.get("utilisation_with_safety_factor"), 2) if r["converged"] else "", r["governing"]["zone"].replace("_", " ") if r.get("governing") else "",
            f(r["quantities"]["pin_tongue_pressure_max_mpa"]) if r.get("quantities") else ""] for r in fe["runs"]])
    for r in fe["runs"]:
        if r.get("printed_pin"):
            pp = r["printed_pin"]
            w(f"`{r['label']}`: **no verdict on the printed pin.** Its peak tension ({f(pp['peak_mpa'])} MPa at {', '.join(f(x, 2) for x in pp['at_mm'])} mm) sits on the pin's")
            w(f"axis at its end face, at the single node that holds the pin along its axis and carries {f(pp['axial_restraint_force_n'])} N there: a point-support")
            w("stress of the model, not bending. The row above judges the printed bodies with the printed pin's stiffness and clearance. The record keeps")
            w("only the pin's single highest tension, so its bending stress is not known from this run; shear on the pin's layers has no declared allowable.")
            w("")
    for base, m in fe["mesh_study"].items():
        if len(m["levels"]) >= 2:
            w(f"Mesh study, {base} (contact-zone size {', '.join(str(h) for h in m['h_contact_mm'])} mm; {', '.join(str(x) for x in m['nodes'])} nodes):")
            w("")
            table(["Quantity", "Values", "Last step", "Verdict"], [[q.replace("_", " "), ", ".join(f(x, 2) for x in v["values"] if x is not None), f"{v['last_step_percent']:+.1f} %", v["verdict"]]
                                                                   for q, v in m["quantities"].items() if v["last_step_percent"] is not None])
        else:
            w(f"Mesh study, {base}: only {m['levels'] or 'no'} level solved; unresolved levels {m['unresolved_levels']}: **no mesh statement**.")
            w("")
    w("Unresolved runs: " + (", ".join(fe["unresolved"]["runs"]) or "none") + ".")
    w("")
w("## 8. Manufacturing reference (CT4, unchanged geometry)")
w("")
w("`process_reference_ct4/` (`PROCESS_REFERENCE.md`): two saved Bambu Studio 02.09.02.62 projects with geometry, placements, 636 project settings")
w("and their G-code; flattened settings; reopen check; toolpath inspection with figures (renderings of the G-code, not slicer screenshots);")
w("manifest with SHA-256 of every file. **A reference process, not the operator's print**: nozzle, plate type, filament and settings of the")
w("operator are unknown, and no print was made with these projects. Reopened by the slicer's command line: no differing setting; the G-code is")
w("not byte-identical after reopening (compared by layers, filament per feature, time and toolpath distance). Not tested: opening in the GUI.")
w("")
w("What the toolpaths show beyond time and mass (details and numbers in `PROCESS_REFERENCE.md` and `toolpath_inspection.json`; counts are for")
w("the clevis part): Arachne still leaves 19 of the 120 cheek-edge intervals of 0.2 to 0.4 mm and 42 of the 59 under 0.2 mm uncovered, 36 of them on a cheek's inner (running)")
w("face at the slot root, which is located and bounded, not solved; the tongue's stop-bearing flank is only partly over support interface (about a")
w("fifth of its bearing band), so the stop face is a mixed overhang and support-contact surface; tree supports reach one cheek's lower edge and")
w("not the other; the pin grooves' upper flank is a flat overhang ring printed over air. Each is a statement about a slice and a hypothesis")
w("for a print.")
w("")
w("## 9. Decision")
w("")
w("Shortlist as built, every cell read from the records above (bounds and open items, no weighted score). Speeds, powers and torques are at")
w(f"{tgt[k]['thrust_n']:.2f} N and {tgt[k]['speed_m_s']:.0f} m/s, a provisional comparison point. Utilisations are hand rows with exploratory allowables and safety factor 2;")
w("the contact column is the candidate's own specimen at the stated load point: the highest metal-pin run, then the highest printed-pin run.")
w("")
rows = []
for n, c in {**cands, **failed}.items():
    dm = c["dimensions"]
    if n in failed:
        rows.append([f"`{n}`", f(dm["diameter_mm"]), "**not buildable as valid solids**", "", "", "", "", "", "", "joint redesign for this size"])
        continue
    a, sw, env, sc, su = c.get("aero"), c.get("sweep") or {}, c.get("folded_envelope_solids"), c["screening"], c.get("surface", {})
    p = a["points"][k] if a else None
    op = (p["candidate"] if p["candidate"].get("status") == "ok" else p["parent"]) if p else None
    who = ("candidate" if p["candidate"].get("status") == "ok" else "parent (candidate sections not covered)") if p else "template parent, earlier record"
    g = sc.get("with_aero") or sc["centrifugal"]
    if "status" in g:
        rows.append([f"`{n}`", f(dm["diameter_mm"]), g["status"], "", "", "", "", "", "", ""])
        continue
    cp = g.get("couple_paths") or {}
    root = max((st_["utilisation_across_layers"] for st_ in (c.get("root") or {}).get(sc["load_point"], {}).get("stations", [])), default=None)
    fe = fes.get(n)
    solved = [r for r in (fe or {"runs": []})["runs"] if r["converged"] and r["pin"]["material"] == "steel" and r.get("utilisation_with_safety_factor") is not None]
    worst = max(solved, key=lambda r: r["utilisation_with_safety_factor"], default=None)
    pla = max((r for r in (fe or {"runs": []})["runs"] if r["converged"] and r["pin"]["material"] == "pla" and r.get("utilisation_with_safety_factor") is not None),
              key=lambda r: r["utilisation_with_safety_factor"], default=None)
    tr =(c.get("play") or {}).get("played_travel")
    rows.append([f"`{n}`", f(dm["diameter_mm"]),
                 f"{f(sw.get('clear_to_deg'), 2)}°",
                 "n/a" if not env else PRIVATE_SIZE if "length_mm" not in env else f"{f(env['length_mm'], 0)} × {f(env['width_mm'], 0)} × {f(env['height_mm'], 0)} mm",
                 f(c["mass"]["rotor_g"]),
                 f"{pt(op)} ({who})" if op else who,
                 f"{f(g['metal_pin_joint']['utilisation'], 2)}; couple {' / '.join(f(cp[x]['utilisation'], 2) for x in ('bearing_cheeks', 'cheek_root')) if cp else 'n/a'}; printed pin {f(g['printed_pin']['utilisation'], 2)}",
                 f(root, 2) if root is not None else "n/a",
                 f"{f(worst['utilisation_with_safety_factor'], 2)} ({worst['label']}, {worst['governing']['criterion'].replace('_', ' ')} at {worst['governing']['zone'].replace('_', ' ')})"
                 + ("; printed pin not solved" if not pla else f"; printed Ø{pla['pin']['diameter_mm']:g} pin {f(pla['utilisation_with_safety_factor'], 2)}"
                    + (" for the printed bodies, no verdict on the pin itself" if pla.get("printed_pin") else "")) if worst else "no contact solution",
                 f"{f(su.get('smooth_deviation_mm'), 2)} mm, {100 * su['max_thickness_ratio']:.0f} %" if su.get("max_thickness_ratio") else "private" if su else "n/a"])
table(["Option", "D [mm]", "Nominal free fold, solids", "Folded envelope", "Rotor [g]", "Speed, power, torque", "Hand rows with aero: joint with a metal pin; couple pin path / face path; printed pin",
       "Root, across layers", "Contact solution: highest utilisation with safety factor (metal pin; printed pin)", "Surface deviation, thickness ratio"], rows)
w("")
w((HERE / "DECISION.md").read_text(encoding="utf-8").strip() if (HERE / "DECISION.md").exists() else "(decision text missing)")
w("")
w("## 10. Reproduce")
w("")
w("```")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/source_build.py        # needs the private PE0 and E63 files")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/section_polars.py outputs/private/source/tasks_baseline.json 20")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/family_study.py")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/candidate.py B 0.70 p6-t20-c18 back40-r73")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/specimen.py B 0.70 p6-t20-c18 back40-r73")
w("python reports/prototype_13in_20261118/real_profile_20261202/tools/fe_candidate.py <fe folder> <work folder> all    # Windows Python with gmsh, PyMAPDL")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/fe_summary.py B 0.70 p6-t20-c18 back40-r73")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/corrections.py")
w("./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/write_readme.py")
w("```")
w("")
w("Private inputs and outputs (`outputs/private/`, git-ignored): the PE0 file, the E63 coordinate file, designs with the station table, section")
w("coordinates and polar tables, the full study table, source-derived solids, specimens and contact-model folders. Public here: implementation,")
w("provenance, check bands, rounded results without station-level columns.")
(HERE / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("README lines", len(L), "candidates", list(cands), "fe", list(fes), "| unused", len(insp), len(reopen))


# ------------------------------------------------------------------------------------------------- ANSYS handoff
H = []
h = H.append
h("# Contact-model handoff for the candidates' specimens (ANSYS MAPDL)")
h("")
h("For an engineer who wants to audit or repeat the contact solutions of `README.md` section 7. Everything below is a numerical model with")
h("exploratory material values; nothing is a measured property or a qualification. The CT4 kit's load steps, allowable forces and contact")
h("results are **not** part of this handoff: each specimen here has its own geometry, loads and identity.")
h("")
h("## Geometry and frames")
h("")
h("| Candidate | Specimen identity | Geometry folder | Bodies |")
h("|---|---|---|---|")
for n, fe in fes.items():
    control = cands[n]["identity"].get("control")
    where = f"`candidates/{n}/fe_{n.lower()}/` (generated by `tools/specimen.py`; STEP files are not committed)" if control else \
        f"`outputs/private/source/candidates/{n}/fe_{n.lower()}/` (private: source-derived blade stub)"
    h(f"| `{n}` | `{str(fe.get('specimen_sha256'))[:12]}` (joint `{str(fe.get('joint_sha256'))[:12]}`) | {where} | `{n}_catal_hinge.step` (clevis part with clamp block), `{n}_dil_hinge.step` (tongue part with load tab), pin generated as a cylinder |")
h("")
h("- **Hinge frame** of the STEP files and of every result: origin on the pin axis at the tongue's mid-plane; x = u along the chord toward the")
h("  trailing edge, y = v along the span outboard, z = w along the pin. Units mm, N, MPa.")
h("- `fe_geometry.json` beside the STEP files holds the joint's dimensions (hole and pin diameters, tongue, cheeks, gaps, lap and wall radii, tab")
h("  lever, clamp position), the printed pin diameters, the reference resultants and the print frames (bed normal of each body in the hinge frame).")
h("- The specimen is a short stub of the blade (12 mm inboard of the root block, 15 mm outboard of the shoulder) with a clamp block and a load tab;")
h("  it is not the full blade. The full-blade resultants are condensed to the pin point (below).")
h("")
h("## Materials and print axes")
h("")
h("PLA: E = 3000 MPa, ν = 0.35, isotropic (exploratory). Steel pin: E = 200 000 MPa, ν = 0.30. Runs labelled `_ortho` multiply E and G across the")
h("printed layers by 0.7 (exploratory, not measured). Stresses are reported per body in its print-derived axes: normal stress across the layers,")
h("resultant shear on the layer plane, principal stresses within the layer plane. Both specimen bodies stand on their fold-side edge in the print")
h("pose, so their layers stack along the chord (u); a printed pin stands upright, layers along its axis (w). Exploratory screening values quoted next")
h("to the peaks: 40 MPa in the layer plane, 20 MPa across the layers; safety factor 2 of the design record.")
h("")
h("## Loads")
h("")
h("| Candidate | Load point | Speed [rpm] | Pin force along the span [N] | Seating moment about the pin [N·mm] | Couple about the chord axis [N·mm] | Along the pin [N] | Couple about the span axis [N·mm] |")
h("|---|---|---|---|---|---|---|---|")
for n, fe in fes.items():
    rc = fe["reference_loads"]
    h(f"| `{n}` | {rc['load_point']} | {f(rc['rpm'], 0)} | {f(rc['pin_force_n'])} | {f(rc['seating_moment_nmm'], 0)} | {f(rc['pin_couple_nmm'], 0)} | {f(rc['pin_axial_force_n'], 2)} | "
      f"{f(rc.get('pin_couple_about_span_nmm_not_applied'), 0)} (**not applied**) |")
h("")
h("- Source of the resultants: the outer blade's free body about the pin point (`clevis.loads`): centrifugal field of the solid's own mass,")
h("  and for a source-derived candidate the complete aerodynamic force and moment (`rotor_family.outer_aero_resultant`); the stop reaction and")
h("  the pin reaction close the balance. Per candidate: " + "; ".join(f"`{n}`: {fe_kind(n)}" for n in fes) + ".")
h("- Application in the model: one force vector on a pilot node at the centre of the load-tab hole, spread over the hole by RBE3. Pull = pin force")
h("  along +v; seating moment = a tab force along +u (moment/lever); couple about the chord axis and the force along the pin = a tab force along +w.")
h("  Realising moments by tab forces adds moment/lever of shear at the pin (stated in each case's note).")
h("- **A couple about the span axis cannot be applied by a force on the span line.** It is listed above and is in no case: an engineer who")
h("  wants it needs a second load point or a remote moment.")
h("")
h("## Contact, supports, solution")
h("")
h("- Contact pairs (CONTA174 / TARGE170, augmented Lagrange, frictional μ = 0.2 unless the label says otherwise, standard behaviour: separation")
h("  and sliding allowed, geometric gaps kept, no adjust-to-touch, no stabilisation damping): pin / tongue hole; pin / each cheek hole; tongue faces /")
h("  cheek inner faces (two pairs, by side); stop tail / pocket wall; other facing edges found by proximity. The pin is at its real diameter, centred")
h("  in the holes: the clearance is kept.")
h("- Supports: clamp block fixed; one pin end node held along the pin axis (stands for the clip). Tongue, pin and load point start out of contact and")
h("  hang on weak springs through hold nodes: load step 1 applies the force with the hold nodes fixed, load step 2 releases them, so the whole force")
h("  goes through the joint. Spring reactions are reported against the load.")
h("- Large-displacement statics (NLGEOM on). Elements: SOLID187 (10-node tetrahedra, gmsh mesh), contact-zone element size per run in the summary.")
h("- A run counts as converged only if the solver converged and the reactions balance the applied force and its moment about the origin within 1 %.")
h("")
h("## Runs and what is open")
h("")
for n, fe in fes.items():
    done = [r for r in fe["runs"] if r["converged"]]
    h(f"**`{n}`**: {len(done)} of {len(fe['runs'])} runs converged. Unresolved: " + (", ".join(fe["unresolved"]["runs"]) or "none") + ".")
    for base, m in fe["mesh_study"].items():
        h(f"- mesh study `{base}`: levels solved {m['levels'] or 'none'}" + ("" if m.get("complete") else " — **incomplete: no convergence statement**") + ".")
    h("")
h("Checks an engineer should still make (none is claimed here):")
h("")
h("1. The mesh-sensitive peaks at sharp re-entrant edges (hole edges at the cheek faces, tail root, cheek root): a manufacturable radius, then a")
h("   converged value, before any of them is compared with an allowable.")
h("2. The couple about the span axis (torsion), which no case applies.")
h("3. Orthotropic stiffness and strength of the printed parts from measured coupons in the two print directions; the 0.7 ratio is a placeholder.")
h("4. The pin fit after printing (hole size, roundness): the model uses nominal diameters; the printed pins differ by 0.1 mm steps.")
h("5. The full blade: the specimen is a stub. Root and blend-zone stresses of the full blade are hand values in `README.md` section 5.")
h("6. Fatigue, creep, temperature and humidity: not modelled.")
h("7. The reconstruction's mass: the file's own section areas would make the outer blade heavier by the factor given in `README.md` section 5.")
(HERE / "ANSYS_HANDOFF.md").write_text("\n".join(H) + "\n", encoding="utf-8")
print("handoff lines", len(H))
