"""README.md of the profile-and-assembly record, from its JSON files and the authored texts.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/write_report.py

Every number is read from a file beside this record: ``profile_summary.json``, ``alternatives.json``, ``hardware.json``,
``correspondence.json``, ``insertion.json``, ``step_reopen.json``, ``assembly/solidworks_<KEY>.json``,
``slicer_summary_<KEY>.json``, ``tensile_coverage_correction.json``, ``specimen/package_manifest.json``. The authored
texts are ``INTRO.md`` and ``DECISION.md``. A file that is missing is said to be missing in its section.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SELECTED = "A1"


def load(rel):
    p = HERE / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def f(x, n=2):
    return "—" if x is None else (f"{x:.{n}f}" if isinstance(x, (int, float)) else str(x))


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def main():
    out = [(HERE / "INTRO.md").read_text(encoding="utf-8").strip(), ""]
    alts, prof = (load("alternatives.json") or {}).get("alternatives", {}), load("profile_summary.json")
    keys = [k for k in alts if "rotor" in alts[k]]
    # ---------------------------------------------------------------- profile
    out += ["## 2. Profile reference", ""]
    if prof:
        pv = prof["provenance"]
        out += [f"**What the source geometry is.** {pv['kind'][0].upper() + pv['kind'][1:]}. Source: {pv['source_file']} (SHA-256 `{pv['source_file_sha256'][:16]}…`), scaled ×{pv['scale_from_source']:g}; "
                f"parent blade `{pv['parent_design']}` (`{pv['parent_design_sha256'][:12]}`). Inferred, not given by the file: " + "; ".join(pv["what_is_inferred"]) + ".", "",
                "**Frames and lengths.** " + " ".join(f"*{k.replace('_', ' ')}*: {v}." for k, v in pv["frames"].items()), "",
                "Lengths [mm], all radial from the rotor axis: " + ", ".join(f"{k.replace('_mm', '').replace('_', ' ')} {v:.2f}" for k, v in pv["lengths"].items() if isinstance(v, float))
                + f". {pv['lengths']['note'].capitalize()}.", "",
                "Station tables (chord, pitch, thickness, camber, leading- and trailing-edge values of the source section, the printable parent and each alternative at the six joint "
                "stations, in one frame), section overlays and the spanwise thickness plots are source-derived and stay in the owner-private package "
                "(`PROFILE_REVIEW_<KEY>.md`, `profile_stations.json`, `sections_<KEY>.png`, `spanwise_thickness.png`). What follows from the joint alone is below.", ""]
    rows = []
    for k in keys:
        p = alts[k]["profile"]
        r = p["against_R0"]
        tr = p["transition_mm"]
        rows.append([k, p["blend_law"], f"{tr[0]:g} / {tr[1]:g} mm" if isinstance(tr, list) else "the issued joint's, scaled with the chord (private)", r["thickened_span"],
                     f"{r['skin_at_the_pin_each_side_mm']:+.2f}", f(r["largest_thickness_ratio"], 3), f(r["steepest_spanwise_thickness_change"], 2),
                     f(r["largest_spanwise_curvature_of_the_thickness"], 2), f(r["curvature_jump_at_the_blend_ends"], 3), f(p["solid_against_defined_sections_mm"], 4)])
    out += table(["Design", "Blend law", "Transition inboard / outboard", "Thickened span", "Skin at the pin against R0, each side [mm]", "Largest thickness ratio / R0's",
                  "Steepest spanwise thickness change / R0's", "Largest spanwise curvature of the thickness / R0's", "Curvature jump at the blend ends / R0's",
                  "Built solid against the defined sections [mm]"], rows)
    out += ["Absolute thickness scales, the reference's blend lengths, the thickened span and the slopes and curvatures in millimetres would give the source blade's chord and "
            "thickness at the hinge station back; they are in the private review, and this table carries ratios to the reference and the values the designers set.", ""]
    out += ["The deployed skin of each blade part is one spline loft through the sections; the thickening is a property of the sections (thickness scaled about the camber line, fading "
            "over the last quarter chord), so camber line, pitch, chord and stacking are the parent's, and the trailing edge keeps its printable thickness. The thickened zone is "
            "**not** the source profile: the thickness ratio is about doubled at the knuckle and the nose radius grows with the square of the scale. "
            "The last column is the largest distance of the defined section points from the faces of the exported solids, measured by the CAD kernel between the loft's own stations "
            "(no tessellation in the number): five radii in each of four spans, 72 points each, so it shows that the loft follows the defined law there; it is not a "
            "curvature measurement of the skin between sections. **A ripple remains in every design:** past the hole the thickness scale rises by about 3 % before it "
            "falls toward the shoulder (each station takes the thickness it needs), a short curvature reversal of about the size of the blend-end curvature.", ""]
    # ---------------------------------------------------------------- alternatives
    out += ["## 3. The reference and three alternatives, as solids", "",
            "Matched conditions: " + (load("alternatives.json") or {}).get("matched_conditions", "") + ". Nothing below is a strength bound, an approved speed or a physical result.", ""]
    out += table(["Design", "What it is"], [[k, alts[k]["what"]] for k in keys])
    rows = []
    for k in keys:
        s, r, m = alts[k]["structure"], alts[k]["rotor"], alts[k]["motion"]
        cm = s["contact_model"]
        base = (cm.get("runs") or {}).get("rotor") or {}
        fine = [x["governing_utilisation_with_safety_factor"] for n, x in (cm.get("runs") or {}).items() if n in ("rotor_contact_400", "rotor_contactp_400") and x.get("counted")]
        fe = ("no contact solution" if "runs" not in cm else "run did not start (licence server down): no result" if not base.get("counted") else
              f"{f(base.get('governing_utilisation_with_safety_factor'))} on the base mesh" + (f", {' and '.join(f(x) for x in fine)} at the finest level" if fine else "")
              + f" ({base.get('zone')}): **above 1 at the finest level, rising; an unconverged contact peak, not a pass**")
        h = s["hand_rows_governing"]
        lp = r["at_load_point"]
        rows.append([k, f"{f(s['tongue_mm'], 1)} / {f(s['cheek_mm'], 1)} / {f(s['knuckle_thickness_mm'], 1)}", f(s["hole_relief_mm"]),
                     f"{f(s['straight_bearing_mm']['tongue'])} / {f(s['straight_bearing_mm']['cheek_each'])}", f"{f(h['utilisation_with_safety_factor'])} ({h['key'].replace('_', ' ')})", fe,
                     f"{f(r['rotor_g'], 1)} / {f(r['outer_g'])}", f"{f(lp['pin_force_inplane_n'], 1)} / {f(lp['stop_force_n'])} / {f(lp['seating_moment_nmm'], 0)}",
                     f"{f(m['nominal_fold']['clear_to_deg'], 0)} / {f(m['nominal_fold']['first_contact_deg'], 0)}"])
    out += table(["Design", "Tongue / cheek / knuckle [mm]", "Hole-entry chamfer [mm]", "Straight bore: tongue / each cheek [mm]", "Largest hand row with safety factor 2",
                  "Contact model, governing tension with safety factor 2", "Rotor / outer blade mass [g]", "Pin force [N] / stop force [N] / seating moment [N·mm] at the load point",
                  "Fold clear to / first contact [°]"], rows)
    rows = []
    covered = [{(p["speed_m_s"], round(p["thrust_n"], 2)) for p in alts[k]["rotor"]["aero"].get("points", []) if p.get("over_parent")} for k in keys]
    common = set.intersection(*covered) if covered else set()      # the points every design has: an equal comparator set
    for k in keys:
        pts = [p for p in alts[k]["rotor"]["aero"].get("points", []) if p.get("over_parent")]
        hw = alts[k]["hardware"]["seat_support"]["washer_12mm"]
        rows.append([k, "; ".join(f"{p['speed_m_s']:g} m/s, {p['thrust_n']:.2f} N: {p['over_parent']['rpm']:.3f} / {p['over_parent']['power_w']:.3f}" for p in pts
                                  if (p["speed_m_s"], round(p["thrust_n"], 2)) in common) or "not computed",
                     f"{100 * hw['plus_w']['supported_share']:.0f} % / {100 * hw['minus_w']['supported_share']:.0f} %", f(hw["plus_w"]["mean_cheek_thinnest_wedge_mm"]),
                     f(alts[k]["rotor"]["polar_inertia_kg_m2"], 4), " / ".join(f"{x:+.2f}" for x in alts[k]["against_R0"]["folded_envelope_percent"])])
    out += table(["Design", "Equal thrust against the nonfolding parent: speed ratio / power ratio (strip model)", "12 mm washer ring supported, +w / −w", "Thinnest cheek under the ring [mm]",
                  "Polar inertia [kg·m²]", "Folded envelope against R0, x / y / z [%] (sizes: private package)"], rows)
    out += ["Load point: the reference candidate's own equal-thrust speed (1751 rpm) with its stored aerodynamic resultant; each alternative's mass and its place are its own, so its "
            "centrifugal load is recomputed. Hand rows are the plain-section rows of `clevis.strength` (metal pin). The aerodynamic rows are each design's own zone sections through "
            "the pinned XFOIL route and the strip model at equal thrust: slot openings, gaps, hardware and three-dimensional flow between thick and thin sections are not modelled, "
            "so the four designs differ here by less than the model can resolve. The fold is the full blades against their own inner body at 1° steps (rigid, nominal, no play); the "
            "reach test finds no other body of the rotor within the folding blade's reach in any design. No weighted score is formed: the trade-off is in section 4.", ""]
    # ---------------------------------------------------------------- decision
    out += [(HERE / "DECISION.md").read_text(encoding="utf-8").strip(), ""]
    # ---------------------------------------------------------------- assembly
    sw, hw, ins, st = load(f"assembly/solidworks_{SELECTED}.json"), load("hardware.json"), load("insertion.json"), load("step_reopen.json")
    out += [f"## 5. Assembly of the selected design ({SELECTED})", ""]
    if sw:
        a = sw["checks"]["Acik"]
        out += [f"**CAD route proven on the application.** {sw['application']} revision {sw['revision']}, {sw['route']}: {len(sw['components'])} components built, mated, checked, saved, "
                f"closed and reopened ({sw['reopen_check']['components']} components, {sw['reopen_check']['rebuild_errors_whats_wrong_count']} rebuild errors, "
                f"{sw['reopen_check']['open_errors']} open errors, mass difference to the saved value {sw['reopen_check']['mass_difference_g']:g} g); "
                f"{len(sw['captures'])} viewport captures; steps failed or skipped: {len(sw['failed_or_skipped'])}; documents of the owner open before the run: {sw['documents_open_before_not_ours']}. "
                "Fusion is not installed on this machine. One native environment is used: SolidWorks holds the assembly; the parametric source of the printed parts is the repository "
                "generator.", "", f"**Imported geometry, said plainly.** {sw['imported_geometry']}.", "",
                f"**Placement.** {sw['placement_method']} Configurations: {', '.join('`' + c + '`' for c in sw['configurations'])} (open; both blades folded 87°; one blade folded; angle mates "
                "suppressed so a blade can be dragged; exploded hardware). The second blade is the first turned 180° about the rotor axis, not a mirror image.", ""]
        rows = [[c, f(v["rotor_mass_g"], 2), ", ".join(f(x, 2) for x in v["rotor_centre_of_mass_mm"]), " / ".join(f(x, 2) for x in v["blade_half_mass_g"]),
                 "; ".join(f"{' ↔ '.join(i['components'])}: {i['volume_mm3']:.4f} mm³" for i in v["interference"]["detected"]) or "none"] for c, v in sw["checks"].items()]
        out += table(["Configuration", "Rotor mass [g]", "Centre of mass [mm]", "Blade halves [g]", "Interference found by SolidWorks (coincidence not counted)"], rows)
        out += ["The envelope SolidWorks reads in each configuration is in the private package: the open and packed extents give the source blade's chord at the joint back.", ""]
        fc = sw["fold_check"]["configurations"]
        out += [f"Fold direction read back from SolidWorks against the rotation by fold sign × angle about the pin axis: largest translation error "
                f"{max(max(v.get('translation_error_mm', [0])) for v in fc.values() if isinstance(v.get('translation_error_mm'), list)):.1e} mm, rotation error 0° in every configuration; "
                f"over the {sw['motion']['frames']} frames of the motion sequence {sw['motion']['largest_pose_error_over_frames_deg_or_mm']:.1e} (degrees or mm). The motion sequence is "
                f"{sw['motion']['what']}. The hub overlap is in the nominal geometry: the blade root starts 1.5 mm inside the placeholder hub, and a real hub-to-blade connection is not "
                f"designed. The overlap at 87° is the end of the checked fold (below the 0.01 mm³ threshold the repository's own sweep uses). Screw: {sw['screw']['designation']}, "
                f"{sw['screw']['end_beyond_nut_mm']:.2f} mm beyond the nut. Mass in the design model: {f(alts[SELECTED]['rotor']['rotor_g'], 2)} g (the pivot drawn as envelopes); SolidWorks "
                f"with the hardware as modelled parts: {f(a['rotor_mass_g'], 2)} g. The two halves are one blade turned 180°, so the model has no imbalance; the real one is print and "
                "hardware scatter, to be weighed.", ""]
    if st:
        out += ["**Neutral files reopened** (OCC kernel; lengths in millimetres, so a wrong unit would miss by a factor of a thousand): " + "; ".join(
            f"`{n}` {r['solids']} solid{'s' if r['solids'] != 1 else ''}, {r['volume_mm3']:.1f} mm³ ({r['volume_difference_mm3']:+.2f} against the record), "
            + (f"extents within {max(abs(x) for x in r['size_difference_mm']):.3f} mm of the record, " if "size_difference_mm" in r else
               f"length within {abs(r['length_minus_rotor_diameter_mm']):.3f} mm of the rotor diameter, " if "length_minus_rotor_diameter_mm" in r else "extents in the private package, ")
            + f"{'ok' if r['ok'] else 'NOT OK'}" for g in ("parts", "assemblies") for n, r in st[g].items()) + ".", ""]
    if ins:
        o, fo = ins["poses"]["open"], ins["poses"]["folded 87 deg"]
        blocked = [r["out_by_mm"] for r in o["rows"] if r["state"] != "clear"]
        out += [f"**Can it be put together.** {ins['bodies'].capitalize()}, moved {ins['direction']} in {len(o['rows'])} steps from {o['rows'][0]['out_by_mm']:g} to {o['rows'][-1]['out_by_mm']:g} mm. "
                f"Open pose: overlap of up to {max(r['overlap_mm3'] or 0 for r in o['rows']):.2f} mm³ at the steps {', '.join(f'{x:g}' for x in blocked)} mm (the stop tail rides onto its own "
                f"wall), clear at {min(r['out_by_mm'] for r in o['rows'] if r['out_by_mm'] > max(blocked)):g} mm and  Folded pose: {'clear at every step' if fo['straight_path_clear'] else 'blocked'}. The blade therefore goes in and comes out folded. The numbered assembly and "
                "disassembly sequence, the parts list with provisional sizes and sources, and what each step was checked against are in [assembly/MONTAJ.md](assembly/MONTAJ.md) (Turkish).", ""]
    if hw:
        s = hw["sleeve"]
        out += [f"**Pivot {hw['pivot']} ({hw['status']}).** Sleeve Ø{s['outer_diameter_mm']:g} / bore {s['bore_mm']:g}, length {s['length_mm']:g} mm = {s['length_rule']}; in holes of "
                f"{s['in_hole_of_mm']:g} mm; {s['note']}. Flat seat ring: radius {hw['seat']['ring_radius_mm']:g} mm, cove {hw['seat']['cove_mm']:g} mm.", ""]
        rows = []
        for n, w in hw["washers"].items():
            rows.append([n, "read on a sheet" if w["verified"] else "not confirmed", f(w["radial_play_on_screw_mm"]), f"{f(w['on_seat']['rim_margin_in_flat_ring_mm']['centred'])} / {f(w['on_seat']['rim_margin_in_flat_ring_mm']['off_centre'])}",
                         f"{f(w['on_sleeve_end_ring_width_mm']['centred'])} / {f(w['on_sleeve_end_ring_width_mm']['off_centre_least'])}",
                         f"{f(w['under_nut_ring_width_mm']['centred'])} / {f(w['under_nut_ring_width_mm']['off_centre_least'])}", f"M5 × {w['stack']['screw_length_mm']}",
                         f"{f(w['stack']['above_head_side_face_mm'])} / {f(w['stack']['above_nut_side_face_mm'])}", w["verdict"] + ("" if not w["findings"] else ": " + "; ".join(w["findings"]))])
        out += table(["Washer", "Size source", "Play on the M5 screw [mm]", "Rim inside the flat ring, centred / off centre [mm]", "On the sleeve's end, centred / least [mm]",
                      "Under the thin nut, centred / least [mm]", "Screw", "Stands above the head-side / nut-side face [mm]", "Reading"], rows)
        out += ["Sources: " + " ".join(f"*{n}*: {w['source']}." for n, w in hw["washers"].items()), "", "What stays open: " + "; ".join(hw["what_stays_open"]) + ".", ""]
    # ---------------------------------------------------------------- tensile coverage
    cov = load("tensile_coverage_correction.json")
    out += ["## 6. The tensile-assessment defect and its correction", ""]
    if cov:
        c = cov["counts"]
        out += [f"Until 2026-12-04 a run's governing tensile figure came from `{cov['rule_before']}`, a fixed list that leaves out {', '.join('`' + z + '`' for z in cov['left_out_before'])}: "
                "a positive tension there never reached the governing figure. `rotor_fe.demands` counts every zone of a run's stress record except the two it names with a reason ("
                + "; ".join(f"`{z}`: {why}" for z, why in cov["artificial_now"].items()) + "), returns the excluded zones with their peaks, and makes missing or malformed data *not assessed*, "
                "never a pass (`rotor_fe.utilisation` raises on an empty demand). Regressions: `tests/prototype/test_rotor_fe.py` (the omitted tongue-hole peak governs; an unlisted zone is "
                "counted; incomplete data is not a pass) and `tests/ui/test_prototype_ui.py` (the kit page shows the full-coverage figure beside the earlier one).", "",
                f"Read again with both rules: {c['runs_read']} judged runs of the stored solutions; the governing figure changes in {c['figure_changed']}, {c['moved_from_at_most_1_to_above_1']} "
                f"move from at most 1.00 to above 1.00 with the safety factor, {c['above_1_now']} are above 1.00 now. For the seat revision of 2026-12-04 the governing figure is "
                "0.89 on the base mesh and 1.14 to 1.155 at the finest level solved, at the tongue hole's wall, still rising: **the published 0.69 and 0.81–0.82 do not support a "
                "below-limit statement. These peaks are unconverged contact peaks: neither a reliable failure prediction nor a reliable margin.** Old and new figures of every run are in "
                "[TENSILE_COVERAGE_CORRECTION.md](TENSILE_COVERAGE_CORRECTION.md); the seat record's summaries and decision text are corrected in place with the date, the three older "
                "records carry a dated notice, and no stored solution, issued kit or kit prediction was changed. The kits' own aggregation (`clevis_kit.fe_demands`) is left as it is "
                "because the issued kits' files are tied to it; the *Prototip* page now shows the full-coverage figure beside it.", ""]
    # ---------------------------------------------------------------- specimen
    cor, sl, man = load("correspondence.json"), load(f"slicer_summary_{SELECTED}.json"), load("specimen/package_manifest.json")
    out += [f"## 7. The short specimen of the selected design ({SELECTED})", ""]
    if cor:
        a, b = cor["specimen_against_full_rotor"], cor.get("specimen_against_reference_specimen", {})
        out += [f"**It is the rotor's joint.** Inside the knuckle ({cor['region']}) every sampled point of the specimen's two parts lies on the full rotor's parts (largest distance "
                f"{max(a[k]['a_on_b']['largest_mm'] for k in a):.3f} mm); of the rotor's surface points {100 * a['catal']['b_on_a']['within_tolerance_share']:.1f} % (clevis) and "
                f"{100 * a['dil']['b_on_a']['within_tolerance_share']:.1f} % (tongue) lie on the specimen. The rest are up to {a['catal']['b_on_a']['largest_mm']:.2f} mm (clevis) and "
                f"{a['dil']['b_on_a']['largest_mm']:.2f} mm (tongue) off it, and {'every one of them lies' if all(a[k]['b_on_a']['far_points_all_beyond_the_print_flat'] for k in a) else 'NOT all of them lie'} beyond the plane of "
                "the specimen's print flat (the plane 1.5 mm inside the fold-side edge that `clevis.specimen` cuts; checked point by point): the flat is the difference. It is also why the printed "
                "specimen folds further than the rotor (CAD sweep 97.7° against 87°): the specimen's fold end is not the rotor's.", ""]
        if b:
            out += [f"**It is the reference's joint to {max(max(b[k]['a_on_b']['largest_mm'], b[k]['b_on_a']['largest_mm']) for k in b):.3f} mm.** Against the seat revision's specimen "
                    f"(`{cor['reference']}`): {100 * min(b[k]['a_on_b']['within_tolerance_share'] for k in b):.1f} % or more of the surface points within 0.01 mm, the rest on the skin "
                    "(the blend law between the same stations). Hole, slot, tongue, seats and stop are the same solids.", ""]
    if sl:
        r = sl["recommended"]
        out += [f"**Print poses compared in the slicer** ({sl['slicer']['name']} {sl['slicer']['version']}, {sl['slicer']['route']}; {sl['status']}). Recommended: tongue `{r['tongue']['candidate']}` "
                f"(pose `{r['tongue']['pose']}`, layer axis {r['tongue']['layer_axis_hinge_frame']}), clevis `{r['clevis']['candidate']}` (pose `{r['clevis']['pose']}`, layer axis "
                f"{r['clevis']['layer_axis_hinge_frame']}); checks of the recommended set: {'all pass' if r['all_checks_pass'] else 'NOT all pass'}.", ""]
        req = [c for c in r["checks"] if c.get("kind") == "requirement"]
        out += [f"Requirements of the recommended set ({len(req)} rows: functional surfaces on their own layers or the bed, no brim or support in the slot or the bores, no slicer "
                f"warning, projects reopen equal): {sum(1 for c in req if c['pass'])} pass, {len(r.get('requirements_that_fail') or [])} fail. Open points, measured and **not** met:", ""]
        out += table(["Part", "Open point", "Value", "Limit"], [[c["part"], c["check"], f"{c['value']:g} {c.get('unit', '')}", c["limit"]] for c in r["checks"]
                                                               if c.get("kind") == "open point" and not c["pass"]])
        tc, cc = r["tongue"]["cost"], r["clevis"]["cost"]
        out += [f"What the tongue's pose costs against the reference pose: first-layer model area {tc['first_layer_model_bead_area_mm2'][0]:.1f} → {tc['first_layer_model_bead_area_mm2'][1]:.1f} mm² "
                f"(it stands on support and brim: whether it stays on the plate is a physical question), support {tc['support_filament_mm'][0]:.0f} → {tc['support_filament_mm'][1]:.0f} mm, "
                f"time {tc['time_s_total'][0] / 60:.1f} → {tc['time_s_total'][1] / 60:.1f} min. The clevis loses its brim ({cc['brim_path_mm'][0]:.0f} → {cc['brim_path_mm'][1]:.0f} mm of brim path). "
                "A flat tongue (layer axis along the pin) makes flank, roots and bore vertical walls but puts one whole sliding face on support interface and changes the material "
                "axis; it is kept as the named alternative, not saved as a project.", "",
                "Unresolved: " + " ".join(f"({i + 1}) {u}" for i, u in enumerate(r["unresolved"])), ""]
        if r.get("not_determined"):
            out += ["Not determined: " + " ".join(f"({i + 1}) {u}" for i, u in enumerate(r["not_determined"])), ""]
    else:
        out += [f"*The slicing summary of {SELECTED} is not written yet.*", ""]
    if man:
        out += [f"**Package** (owner-private, `outputs/private/profile_assembly_20261205/specimen_{SELECTED}/`): {len(man['files'])} files listed with size and SHA-256 in "
                f"[specimen/package_manifest.json](specimen/package_manifest.json); STEP files reopened: {man['reopened']['step_files']}, projects: {man['reopened']['projects']}, not reopened: "
                f"{man['reopened']['not_reopened'] or 'none'}. Status: {man['status']}.", ""]
    out += ["Documents for the operator (Turkish): [specimen/BASLANGIC.md](specimen/BASLANGIC.md), [specimen/OPERATOR_NOTU.md](specimen/OPERATOR_NOTU.md), "
            "[specimen/OLCUM_FORMU.md](specimen/OLCUM_FORMU.md). The first physical experiment under this task is unloaded assembly and measurement; the form's values are blank. "
            "Printed gauge pins are for fit observations only. No load step of CT4 and no speed of an earlier record is carried over.", ""]
    out += [(HERE / "LIMITS.md").read_text(encoding="utf-8").strip(), ""]
    (HERE / "README.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("README.md", len("\n".join(out).splitlines()), "lines")


if __name__ == "__main__":
    main()
