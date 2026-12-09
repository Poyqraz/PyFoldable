"""Sections 3 onward of this record's README: the revision's contact runs, folding, slicing, the specimen package."""
import math

PAIRS = (("retain_head", "head washer on its seat (−w)"), ("retain_clip", "nut washer on its seat (+w)"), ("pin_cheek_neg", "pin in the −w cheek hole"),
         ("pin_cheek_pos", "pin in the +w cheek hole"), ("pin_tongue", "pin in the tongue hole"), ("stop", "stop tail on its wall"))
ZONES = (("cheek_hole_neg", "−w cheek at the hole"), ("cheek_hole_pos", "+w cheek at the hole"), ("tongue_hole", "tongue at the hole"),
         ("tail_root", "tail root"), ("stop_wall", "stop wall"))
CLAIMS = (("tail root (2 mm radius)", ("tail_root_low.", "tail_root_high.")),
          ("governing tension in the printed bodies", ("bodies.governing_ratio", "zone ")),
          ("hole and seat regions (fixed probes)", ("cheek_hole_neg.", "cheek_hole_pos.", "tongue_hole.", "pin_body.", "pin_body_same.")),
          ("contacts: pressure, area, force", ("retain_head.", "retain_clip.", "pin_cheek_neg.", "pin_cheek_pos.", "pin_tongue.", "stop.")),
          ("global response", ("strain_energy", "tilt_about", "pin.section")))


def later(out, load, f, norm, table, run_of, best, gov, NAME, BACK, OLD, STUBS, pick):
    s = load(f"candidates/{NAME}/fe_summary.json")
    out.append("## 3. Contact model of the revision\n")
    if not s:
        out.append(f"*No summary of `{NAME}` yet.*\n")
    else:
        runs_table(out, s, f, norm, table, gov)
        base = best(s)
        if base:
            areas(out, s, base, f, norm, table)
            studies(out, s, f, table, run_of)
            sensitivity(out, s, load, f, norm, table, run_of, best, gov, STUBS, pick)
        else:
            out.append("*The base run of the revision is not counted: no result is drawn from it.*\n")
        stopped(out, load("stopped_runs.json"), f, table)
    comparators(out, load, f, table, run_of, best, gov, NAME, BACK, OLD)
    folding(out, load(f"candidates/{NAME}/motion.json"), f, table)
    slicing(out, load("slicer_summary.json"), f, table)
    package(out, load("specimen/package_manifest.json"), table)


def stopped(out, st, f, table):
    out.append("### 3.6 Runs that were stopped by hand\n")
    if not st:
        out.append("*`stopped_runs.json` is missing.*\n")
        return
    out.append(st["what"] + "\n")
    out.append(table(["Specimen", "Run", "Coupling", "Solver setting", "Minutes", "Stopped in load step", "At time (increment)", "Observation", "Why stopped"],
                     [[r["specimen"], f"`{r['label']}`", r["coupling"], r["solver_settings"], r["minutes"], r["load_step"], f"{f(r['time'], 3)} ({f(r['time_increment'], 4)})",
                       r["observation"], r["why_stopped"]] for r in st["runs"]]))
    out.append("Together with the earlier record's failed runs (every one of them ended by the solver itself with *solution not converged* in the second load step, "
               "by its own log) these say where the difficulty is: with the beam-spider coupling the second load step, in which the force along the pin and the "
               "two remaining couples are added, is slow or does not converge; the linear coupling passes it in a few increments. Neither a faster contact "
               "stiffness update nor the unsymmetric matrix removed it in the time given. No tolerance or check was changed to get a run counted.\n")


def stop_n(r, norm):
    return norm(((r.get("sharing") or {}).get("stop") or {}).get("force_n"))


def runs_table(out, s, f, norm, table, gov):
    rows = []
    for r in s["runs"]:
        g = gov(r) if r["usable"] else None
        rows.append([f"`{r['label']}`", "yes" if r["usable"] else "**no**: " + "; ".join(r["reasons"])[:230],
                     "stored" if str(r.get("identity") or "").startswith("stored") else "recorded fields" if r.get("identity") else "—",
                     "—" if not g else f"{f(g[0])} ({f(g[1], 1)} MPa, {g[2]}, {g[3]})", f(stop_n(r, norm)) if r["usable"] else "—",
                     f((r.get("tongue_rotation_deg") or [None])[0]) if r["usable"] else "—",
                     f(max((abs(x) for x in ((r.get("checks") or {}).get("applied_vs_reacted") or {}).get("error", [])[3:]), default=None), 1),
                     f((r.get("solver") or {}).get("seconds"), 0)])
    c = s["contract"]
    gate = 0.02 * max(sum(x * x for x in s["load_points"][s["reference_point"]]["wrench"][3:]) ** 0.5, 1.0)
    out.append(f"Specimen `{s['candidate']}` (joint `{s['joint_sha256'][:12]}`, specimen `{s['specimen_sha256'][:12]}`); every run is read with the strict contract "
               f"(stored physical-case identity required: {c['strict']}). The series uses the linear coupling (RBE3) of the earlier record's mesh studies; a label "
               "ending in `_x` uses the beam-spider coupling, with `u` the unsymmetric Newton matrix and `k` the contact stiffness updated at every iteration. "
               "The linear coupling keeps the lever arms of the undeformed model, so with the tongue tilted it carries the moments a few N·mm off: the column "
               "*moment error* is the largest difference between an applied and a reacted moment component, and the gate is 2 % of the moment scale "
               f"({f(gate, 1)} N·mm at the reference point).\n")
    out.append(table(["Run", "Counted", "Identity", "Governing utilisation with safety factor 2 (stress, criterion, zone)", "Stop force [N]", "Tongue tilt about the chord [°]",
                      "Moment error [N·mm]", "Solve [s]"], rows))
    out.append("*Counted* means: every load step converged, intended against applied and applied against reacted loads agree about two points, the weak supports "
               "carry under 2 % of the load, tongue and pin balance as free bodies, and the run's physical case is the one the current files give. It says "
               "nothing about mesh convergence, which is judged per quantity below.\n")


def areas(out, s, base, f, norm, table):
    out.append(f"### 3.1 Seats and contacts in the base run `{base['label']}`\n")
    seats, sh = base.get("seats") or {}, base["sharing"]
    rows = []
    for name, text in PAIRS[:2]:
        st, c = seats.get(name) or {}, sh.get(name) or {}
        bn = c.get("by_node") or {}
        rows.append([text, f(st.get("pin_face_area_mm2"), 1), f(st.get("seat_area_under_element_mm2"), 1), f(st.get("seat_area_within_reach_mm2"), 1), f(norm(c.get("force_n"))),
                     f"{f(c.get('closed_area_mm2'))} ({c.get('elements_with_pressure', '—')} of {c.get('contact_elements', '—')} elements)",
                     "—" if "error" in bn or not bn else f"{f(bn.get('area_mm2'))} ({bn.get('nodes_with_pressure')} nodes)",
                     f"{f(c.get('pressure_max_mpa'), 1)} / {'—' if 'error' in bn or not bn else f(bn.get('pressure_max_mpa'), 1)}"])
    out.append(table(["Element", "1 nominal ring, as meshed [mm²]", "2a seat under the element, as meshed [mm²]", "2b targets selected [mm²]", "Force [N]",
                      "3 area with pressure, element average [mm²]", "3 area with pressure, by node [mm²]", "Largest pressure, element average / nodal [MPa]"], rows))
    out.append("Columns 1 to 2b are geometry of the mesh and do not depend on the load. Column 3 is the solved state: faces of the pin's element whose averaged "
               "pressure exceeds 2 % of the pair's largest, and the same from the pressure at each face's six nodes. A nut washer that carries nothing is at its "
               "axial play, not in contact. A patch of a few faces is not a resolved pressure: see the mesh verdicts.\n")
    rows = []
    for name, text in PAIRS[2:]:
        c = sh.get(name) or {}
        bn, stt = c.get("by_node") or {}, c.get("status_elements") or {}
        rows.append([text, f(norm(c.get("force_n"))), f"{f(c.get('pressure_max_mpa'), 1)} / {'—' if 'error' in bn or not bn else f(bn.get('pressure_max_mpa'), 1)}",
                     f"{f(c.get('closed_area_mm2'))} / {'—' if 'error' in bn or not bn else f(bn.get('area_mm2'))}",
                     f"{stt.get('sticking', '—')} / {stt.get('sliding', '—')} / {stt.get('between_open_and_closed', '—')}", f(c.get("contact_edge_mean_mm")),
                     f"{1000.0 * c['penetration_max_mm']:.2f}" if c.get("penetration_max_mm") is not None else "—"])
    out.append(table(["Contact", "Force [N]", "Largest pressure, element average / nodal [MPa]", "Area with pressure, element average / by node [mm²]",
                      "Elements sticking / sliding / between open and closed", "Contact face edge [mm]", "Largest penetration [µm]"], rows))
    out.append("An element's status is one averaged value, so an element with one closed corner reads between open and closed: it is counted as open by the "
               "first two numbers and listed by the third. That is why a pair can carry a force with no element counted as closed.\n")
    rows = [[text, f((base.get("zones") or {}).get(z, {}).get("in_plane_mpa"), 1), f((base.get("zones") or {}).get(z, {}).get("across_layers_mpa"), 1)] for z, text in ZONES]
    out.append(table(["Zone (nodal peak)", "Tension in the layer plane [MPa] (allowable 40)", "Tension across the layers [MPa] (allowable 20)"], rows))


def studies(out, s, f, table, run_of):
    out.append("### 3.2 Mesh studies: one verdict per quantity\n")
    st = {k: v for k, v in s["mesh_studies"].items() if isinstance(v, dict)}
    if not st:
        out.append("*No mesh series has been solved.*\n")
        return
    crit = s["mesh_criterion"]["rule"]
    out.append(f"Criterion, declared before the first study and unchanged: {crit} A series counts as a refinement study only if its levels are runs of one "
               f"physical case with different meshes and each level's size in the region is at most {s['contract']['level_ratio']:g} of the one before.\n")
    for title, keys in CLAIMS:
        rows = []
        for k, v in st.items():
            q = k.split(": ", 1)[1] if ": " in k else k
            if not any(q.startswith(p) for p in keys) or v["verdict"] == "insufficient levels":
                continue
            rows.append([k, ", ".join(f(x, 3) for x in v["values"] if x is not None), ", ".join(f(x, 2) for x in v["sizes_mm"] if x is not None), f"**{v['verdict']}**", v["why"]])
        if rows:
            out.append(f"**{title}**\n")
            out.append(table(["Quantity", "Values, coarse to fine", "Region size [mm]", "Verdict", "Why"], rows))
    levels = sorted({lab for v in st.values() for lab in v.get("levels", [])}, key=lambda lab: (len(lab), lab))
    rows = []
    for lab in levels:
        r = run_of(s, lab)
        if not r or not r["usable"]:
            rows.append([f"`{lab}`", "not counted", "", "", "", "", ""])
            continue
        p, mc = r.get("probes") or {}, r.get("mesh_counts") or {}
        ch, tg = p.get("cheek_hole_neg") or {}, p.get("tongue_hole") or {}
        rows.append([f"`{lab}`", sum((mc.get("nodes") or {}).values()), mc.get("contact_elements"),
                     f"{f(ch.get('edge_mean_mm'))} / {f(tg.get('edge_mean_mm'))}", f"{f(ch.get('elements_across_thickness'), 1)} / {f(tg.get('elements_across_thickness'), 1)}",
                     f"{f(ch.get('elements_around_hole'), 0)} / {f(tg.get('elements_around_hole'), 0)}", f"{f(ch.get('quality_min'), 3)} / {f(tg.get('quality_min'), 3)}"])
    out.append("**The levels as meshed** (cheek region / tongue region around the hole):\n")
    out.append(table(["Level", "Nodes", "Contact elements", "Mean edge [mm]", "Elements through the section", "Elements around the hole", "Worst element quality (1 = regular)"], rows))
    out.append("Solver convergence (every load step, in the runs table), root convergence, contact convergence and convergence of the governing tension are four "
               "different statements. A verdict on one is no evidence for another.\n")


def sensitivity(out, s, load, f, norm, table, run_of, best, gov, STUBS, pick):
    base = best(s)

    def line(r, what):
        g = gov(r) if r and r.get("usable") else None
        if not g:
            return [what, "not counted: " + "; ".join(r.get("reasons") or [])[:160] if r else "no stored run (stopped by hand or not started: section 3.6)", "", "", "", "", ""]
        z, sh = r.get("zones") or {}, r["sharing"]
        return [what, f"{f(g[0])} ({g[3]})", f(z.get("cheek_hole_neg", {}).get("across_layers_mpa"), 2), f(z.get("tongue_hole", {}).get("in_plane_mpa"), 2), f(stop_n(r, norm)),
                f((r.get("tongue_rotation_deg") or [None])[0]), f(norm((sh.get("retain_head") or {}).get("force_n")))]
    head = ["Case", "Governing utilisation with safety factor (zone)", "−w cheek hole, across layers [MPa]", "Tongue hole, in plane [MPa]", "Stop force [N]",
            "Tilt about the chord [°]", "Head washer force [N]"]
    out.append("### 3.3 Boundary distance: the blade stub\n")
    rows = []
    for name, stub in STUBS:
        t = load(f"candidates/{name}/fe_summary.json")
        rows.append(line(best(t) if t else None, f"stub {stub:g} mm beyond the knuckle" + (" (the specimen)" if name == s["candidate"] else "")))
    out.append(table(head, rows))
    out.append("The same joint, load and mesh sizes; only the length of blade between the knuckle and the coupled end changes (the coupling takes the last 12 mm). "
               "The differences are observed differences between three models, not an error bound.\n")
    out.append("### 3.4 Where the load acts as the tongue tilts\n")
    alt = pick(s, "rotor_at_coupling")
    out.append(table(head, [line(base, "dead load at the outer blade's centre of mass (the reference)"), line(alt, "dead load at the coupled stub end")]))
    lt, la = base.get("load_travel") or {}, (alt or {}).get("load_travel") or {}
    if lt:
        out.append(f"In the reference run the load point travels {f(norm(lt.get('load_point_travel_mm')))} mm and the moment reacted about the fixed hinge origin is "
                   f"M = ({', '.join(f(x, 1) for x in lt['reacted_about_fixed_origin'][3:])}) N·mm against the intended ({', '.join(f(x, 1) for x in base['wrench'][3:])})"
                   + (f"; with the load at the stub end it is ({', '.join(f(x, 1) for x in la['reacted_about_fixed_origin'][3:])}) N·mm" if la and alt.get("usable") else "") + ".\n")
    out.append("Both are dead loads: a fixed force and couple that travel with a point of the blade. The agreement of the initial resultant with the intended one "
               "(checked before every solve) is therefore a statement about the undeformed model. A centrifugal field would change with the blade's position (it "
               "pulls a tilted blade back) and an aerodynamic load with its attitude; neither update is modelled. The two rows bracket where a dead load can "
               "act, not that physics.\n")
    out.append("### 3.5 Axial play, the adverse point, the fixture case\n")
    rows = [line(base, "nominal play 0.15 mm (the reference)"), line(pick(s, "rotor_gapmax"), "largest play 0.35 mm"),
            line(pick(s, "rotor_allowance_speed_knuckle_"), "adverse point (2097 rpm scenario)"), line(pick(s, "fixture_tab"), "fixture: one force at the tab hole")]
    out.append(table(head, rows))
    out.append("The adverse point is a scenario (the knuckle's span carrying no thrust and a drag coefficient of 1 on its thickness), not a measured requirement and "
               "not an upper bound. No speed margin follows from one nominal point, and a contact result is not scaled to another load. The fixture case is the "
               "single force a tab fixture can apply: another loading, kept under its own name.\n")


def comparators(out, load, f, table, run_of, best, gov, NAME, BACK, OLD):
    out.append("## 4. Comparators\n")
    new, old, back = load(f"candidates/{NAME}/fe_summary.json"), load(f"audit_of_20261203/{OLD}/fe_summary.json"), load(f"audit_of_20261203/{BACK}/fe_summary.json")
    rows = []
    for text, s_, labels in (("forward, 2 mm root, whole seats, pivot S5 (this revision)", new, ("rotor_xk", "rotor_x", "rotor")),
                             ("forward, 2 mm root, issued seats, kit-size head (earlier record)", old, ("rotor_rootlow_500_x", "rotor")),
                             ("backward, Ø6 pin (comparator, base mesh)", back, ("rotor",))):
        r = next((run_of(s_, lab) for lab in labels if s_ and run_of(s_, lab) and run_of(s_, lab)["usable"]), None)
        g = gov(r)
        rows.append([text, "—" if not r else f"`{r['label']}`", "—" if not g else f"{f(g[0])} ({f(g[1], 1)} MPa, {g[2]}, {g[3]})",
                     "—" if not r else ("stored" if str(r.get("identity") or "").startswith("stored") else "recorded fields")])
    out.append(table(["Design", "Run", "Governing utilisation with safety factor 2", "Identity"], rows))
    if back:
        k = next((k for k in back["mesh_studies"] if "stop_wall_corner.s_across_layers_max" in k), None)
        v = back["mesh_studies"].get(k) if k else None
        if v:
            vals = [x for x in v["values"] if x is not None]
            out.append(f"The backward comparator's base-mesh value and its refined values are not of equal confidence. Its governing place is the stop wall's corner: "
                       f"across-layer tension {', '.join(f(x, 2) for x in vals)} MPa at region sizes {', '.join(f(x, 2) for x in v['sizes_mm'] if x is not None)} mm "
                       f"(**{v['verdict']}**: {v['why']}). With the safety factor that is {f(2 * vals[0] / 20.0)} on the base mesh and {f(2 * vals[-1] / 20.0)} at the "
                       "finest level solved, and still rising: the comparison says the backward design is above the exploratory limit, not by how much.\n")
    out.append("The earlier forward record used a 12 mm head on seats that did not hold it (section 2): its head contact was a model of a seat the solid did not "
               "have. Its tail-root result does not depend on the head and stands as that record's result; it is not evidence for this revision, whose own "
               "root check is in section 3.2.\n")


def folding(out, m, f, table):
    out.append("## 5. Folding of the exact revised assembly\n")
    if not m:
        out.append("*`motion.json` is not written yet.*\n")
        return
    n, sh, hw, p, acc = m["nominal_fold"], m["short_specimen_sweep"], m["hardware"], m["played"], m["access"]
    out.append(f"`tools/motion.py` builds this joint's own solids (the stored sweep and play of the base candidate belong to the sharp-root joint with the "
               f"earlier seats and are not used) and records `candidates/{m['name']}/motion.json`. Rigid nominal solids at sampled states: not a proof over a "
               "continuous range of angle or play.\n")
    out.append(f"**Nominal fold, full blades (hub to tip, {n['step_deg']:g}° steps, refined to 0.25°):** clear to **{n['clear_to_deg']:.2f}°**, in contact at "
               f"{p['nominal_contact_deg']:g}° (the outer blade's shoulder on a cheek rim; the first {n['step_deg']:g}° sample in contact is {n['first_contact_deg']:g}°); "
               f"failed poses: {len(n['failed_poses_deg'])}; the stop engages. The rest of the rotor (hub, opposite blade, its "
               f"pivot) is {'out of reach' if all(b['out_of_reach'] for b in m['rotor_reach']['bodies'].values()) else '**within reach**'} (reach from "
               "bounding-box corners, an upper bound; the reach and its margins are a blade part's extent and are in the private record).\n")
    ss, st = sh["short_joint"], sh.get("specimen_as_stored") or {}
    out.append(f"**Short-specimen travel (not the rotor's):** the joint on its stubs against its own inner body is clear to {ss['clear_to_deg']:.2f}°, like the full "
               f"blades; the specimen as it is printed (clamp block, load tab, and both parts cut flat just inside the fold-side edge), as stored with the "
               f"specimen record, to {f(st.get('clear_to_deg'))}° ({f(st.get('step_deg'), 0)}° steps, refined). The two differ in the fixtures and in that flat: "
               "the flat removes the edge strip where the shoulder meets the cheek rim at 87°. That reading follows from how the specimen is built; it was not "
               "checked by a run of its own. The printed specimen is therefore expected to fold further than the rotor's joint, and its angle says nothing "
               "about the rotor's travel.\n")
    rows = []
    for part in ("sleeve", "washer_head", "washer_nut", "screw_head", "nut"):
        rows.append([part.replace("_", " ")] + [f"{f(hw['nominal_fold']['by_position'][pos][part]['smallest_clearance_mm'], 2)} / "
                                                f"{f(hw['played']['by_position'][pos][part]['smallest_clearance_mm'], 2)}" for pos in hw["positions"]])
    out.append("**Pivot S5 in the fold** (smallest distance to the folding body: nominal fold over its angles / the 81 played poses; the stack at three "
               "positions in its axial play):\n")
    out.append(table(["Part"] + list(hw["positions"]), rows))
    touch = max(v["sleeve"]["touching_states"] for v in hw["played"]["by_position"].values())
    out.append(f"The sleeve is the pin: in {touch} of 81 played poses the tongue's hole wall lies on it (the play taken up on the pin; overlap below the 0.01 mm³ "
               f"threshold). No pose brings the tongue onto a washer: the smallest distance is {m['retention_in_hand_motion']['smallest_clearance_tongue_to_a_washer_mm']:.2f} mm, "
               "a whole cheek. The hardware is drawn as bodies of revolution about the fold axis, so these distances do not depend on the fold angle (checked "
               f"on {hw['fold_angle_check']['poses']} poses at two more angles).\n")
    free = all(v["free"] for v in acc["by_side_and_pose"].values())
    out.append(f"**Access:** a cylinder of {acc['cylinder_radius_mm']:g} mm radius along the pin axis, {acc['free_length_beyond_hardware_mm']:g} mm beyond the screw head and "
               f"beyond the nut, is {'free' if free else '**not free**'} of both blades and the hub with the blades open and folded at {acc['folded_at_deg']:g}°.\n")
    a, b, c = p["a_whole_pose_set_clear"], p["b_passable_with_reduced_float"], p["c_stopped_or_unresolved"]
    out.append(f"**Played motion** ({p['poses_solved']} of {p['poses_in_the_set']} poses, {p['states_solved']} states; {p['pin']}, float {p['in_plane_float_mm']:g} mm "
               f"diametral at {100 * p['float_fraction']:.0f} %; every change of class located within {p['changes_located_within_deg']:g}°). Three different "
               "statements:\n")
    out.append(f"- (a) *every pose clear with its whole float*: at each sampled angle from {a['from_deg']:g}° to {a['to_deg']:g}°;\n"
               f"- (b) *passable when part of the in-plane float is given up*: to {b['to_deg']:g}° ({b['reduced_states']} states in {b['poses_with_a_reduced_state']} "
               f"poses are not clear with the whole pose: {sum(1 for r in p['reduced_float'] if r['class'] == 'intended stop seating')} are the blade seated on its "
               f"stop at or just off the open pose, {sum(1 for r in p['reduced_float'] if r['class'] != 'intended stop seating')} are contact-constrained);\n"
               f"- (c) *what ends it*: at {c['first_angle_not_passable']['fold_deg']:g}° "
               + ", ".join(f"{v} poses are {'at the ' + k if k != 'clear' else 'still clear'}" for k, v in c["first_angle_not_passable"]["classes"].items())
               + f"; binding states: {c['binding_states']}; unresolved states: {c['unresolved_states']}.\n")
    rows = [[f"{r['fold_deg']:g}"] + [r["classes"].get(k, 0) for k in ("clear", "intended stop seating", "sliding or contact-constrained motion", "binding",
                                                                         "nominal fold end", "unresolved geometry")] for r in p["by_angle"]]
    out.append(table(["Fold angle [°]", "clear", "intended stop seating", "contact-constrained", "binding", "nominal fold end", "unresolved"], rows))
    if p["unresolved"]:
        clear = {(r["pose"], r["fold_deg"]): r.get("in_plane_fraction") for r in p["reduced_float"]}
        out.append("Unresolved (a kernel failure, kept as such): " + "; ".join(
            f"`{u['pose']}` at {u['fold_deg']:g}° during the {u['stage']}: the kernel failed at {100 * u['in_plane_fraction']:.0f} % of the float, and the largest "
            f"share found clear is {'not known' if clear.get((u['pose'], u['fold_deg'])) is None else format(100 * clear[(u['pose'], u['fold_deg'])], '.0f') + ' %'} "
            "(a lower bound: the failed share may or may not be clear)" for u in p["unresolved"]) + ".\n")
    out.append("Reading: the seated blade limits its own play at the open stop (the float pushed into the stop is the stop working, not a clearance fault); at "
               "every sampled angle from 15° to 86° (15° apart up to 75°, 1° apart from 81°) every pose is clear, and nothing is claimed between the samples; "
               "at 87.0° nine poses pushed toward the shoulder side meet a cheek rim unless part of their float is given up, and for three of those the kernel "
               "failed inside the bisection, so their clear share is a lower bound; 87.25° is the fold's own end. The end of travel of the poses still clear "
               "at 87.25° was not located. A blocked or unresolved end is not summarised as clear: with play, the fold is shown at the sampled angles to 86° "
               "and passable to 87°.\n")


def slicing(out, sl, f, table):
    out.append("## 6. Slicer evidence\n")
    if not sl:
        out.append("*`slicer_summary.json` is not written yet.*\n")
        return
    out.append(sl.get("summary_text") or "*The slicer summary has no summary text.*\n")


def package(out, man, table):
    out.append("## 7. The specimen package (owner-private)\n")
    if not man:
        out.append("*`specimen/package_manifest.json` is not written yet.*\n")
        return
    rows = [[f"`{k}`", v["bytes"], f"`{v['sha256'][:16]}…`"] for k, v in man["files"].items()]
    out.append(f"Folder `outputs/private/seat_specimen_20261204/` (git-ignored: the solids are cut from the owner's source-derived blade). One revision: joint "
               f"`{man['joint_sha256'][:12]}`, specimen `{man['specimen_sha256'][:12]}`. {len(rows)} files; names, sizes and SHA-256 (first 16 digits):\n")
    out.append(table(["File", "Bytes", "SHA-256"], rows))
