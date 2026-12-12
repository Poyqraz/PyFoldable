"""TABLES_<KEY>.md of this record: every table of the selected revision, written from the JSON files beside it.

    python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/tables.py B3

Reads ``cycle_<KEY>.json``, ``fold_limit_<KEY>.json`` (and A1's, B4's when present), ``envelope_<KEY>.json``,
``hub_<KEY>.json``, ``candidates/<name>/fe_summary.json`` and ``pyfoldable.prototype.clevis_kit`` for the pivot's float.
A file that is missing is said to be missing. No number is typed here.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[2]))


def load(rel):
    p = HERE / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def f(x, n=2):
    return "—" if x is None else f"{x:.{n}f}"


def cycle(key):
    d = load(f"cycle_{key}.json")
    if d is None:
        return [f"`cycle_{key}.json` is missing.", ""]
    out = ["## Fold cycle", "", f"Model `{d['model_id']}`; {d['statement']}. Limits: " + "; ".join(d["limits"]) + ".", ""]
    b, ref = d["blade"], d["reference_speed"]
    out += [f"Outer blade: {1e3 * b['mass_kg']:.2f} g, {1e9 * b['hinge_inertia_kg_m2']:.0f} g·mm² about the hinge axis, model fold end {b['theta_max_deg']:.2f}° "
            f"({b.get('fold_end_basis', 'basis not recorded')}). "
            f"Reference speed {ref['rpm']:.0f} rpm. Aerodynamic input: {d['aero_input']['label']} ({1e3 * d['aero_input']['hinge_moment_on_theta_nm']:.2f} N·mm on the fold "
            f"angle, deployed; folded values bounded by {', '.join(d['aero_input']['folded_bounds_run'])}; without data: {', '.join(d['aero_input']['without_data'])}).", ""]
    st = d["static"]
    th = st["theta_deg"]
    pick = [0, len(th) // 3, 2 * len(th) // 3, len(th) - 1]
    cf, pl = st["centrifugal_torque_at_reference_nm"], st["planar_formula"]
    rows = [["centrifugal, this hinge axis"] + [f(1e3 * cf[i], 1) for i in pick],
            ["centrifugal, pin taken parallel to the shaft"] + [f(1e3 * pl["centrifugal_torque_at_reference_planar_nm"][i], 1) for i in pick]]
    for ramp, e in st["euler_torque_nm_by_ramp_s"].items():
        rows.append([f"angular acceleration, rundown in {ramp} s ({e['acceleration_rad_s2']:.0f} rad/s²)"] + [f(1e3 * e["rundown"][i], 2) for i in pick])
    g = st["gravity_torque_nm"]
    for name, v in g.items():
        rows.append([f"gravity, {name.replace('_', ' ')}"] + [f(1e3 * v[i], 2) for i in pick])
    for name, v in st["capacity_at_reference_nm"].items():
        rows.append([f"static friction capacity, {name.replace('_', ' ')}"] + [f(1e3 * v[i], 1) for i in pick])
    out += ["### Torques on the fold angle at the reference speed [N·mm] (negative opens, positive folds)", ""]
    out += table(["Term"] + [f"θ = {th[i]:.1f}°" for i in pick], rows)
    out += [f"The planar formula (pin parallel to the shaft) differs from this hinge axis by {100 * pl['centrifugal_error_at_deployed_fraction']:.1f} % of the "
            f"centrifugal torque at the deployed stop and {100 * pl['euler_error_at_deployed_fraction']:.1f} % of the angular-acceleration torque.", ""]
    dp = st["deploy_at_reference"]
    worst = min(dp.items(), key=lambda kv: kv[1]["opening_load_over_capacity_min"])
    out += [f"At the steady reference speed the opening load is above the static friction capacity at every angle in "
            f"{sum(1 for v in dp.values() if v['opens_on_whole_path'])} of {len(dp)} friction and contact states; smallest ratio "
            f"{worst[1]['opening_load_over_capacity_min']:.2f} ({worst[0].replace('_', ' ')}, at θ = {worst[1]['at_theta_deg']:g}°).", ""]
    fr = d["friction_assumed"]
    out += ["Friction levels (assumed, static / kinetic): " + ", ".join(f"{k} {v[0]:g} / {v[1]:g}" for k, v in fr["levels_mu_static_mu_kinetic"].items())
            + ". Contact states: " + "; ".join(f"*{k.replace('_', ' ')}*: {v['what']}" for k, v in fr["contact_states"].items()) + ".", ""]
    out += ["### Prescribed speed histories, nine friction and contact states each, no return spring", ""]
    rows = []
    for name, m in d["matrix_summary"].items():
        if not name.startswith("friction_matrix"):
            continue
        rows.append([d["histories"].get(name.replace("friction_matrix__", "orientation__") + "_horizontal", {}).get("label") or name.split("__")[1],
                     f"{m['deployed_and_seated']} / {m['runs']}", f"{1e3 * m['impact_energy_peak_j']:.1f}", f"{m['released_on_rundown']} / {m['runs']}",
                     f"{m['release_rpm_min']:.0f} to {m['release_rpm_max']:.0f}", f"{m['closed_at_the_end']} / {m['runs']}", f(m["shaft_torque_peak_nm"], 3)])
    out += table(["History", "Deployed and seated", "Largest impact energy at a stop [mJ]", "Left the open stop on rundown", "at [rpm]", "Folded at the end",
                  "Peak shaft torque demanded by one blade [N·m]"], rows)
    seat = [r["first_seat_open"]["rpm"] for r in d["runs"] if r["group"] == "friction_matrix" and r.get("first_seat_open")]
    out += [f"Speed at the first arrival on the open stop over these runs: {min(seat):.0f} to {max(seat):.0f} rpm.", ""]
    groups = {}
    for r in d["runs"]:
        groups.setdefault(r["group"], []).append(r)
    out += ["### Other cases (mid friction, centred contact unless named)", ""]
    rows = []
    for gname in ("orientation", "forward_flight_aero", "restitution", "initial_angle", "constant_speed", "abrupt_reduction", "stop_restart", "reverse_rotation"):
        for r in groups.get(gname, []):
            extra = ", ".join(f"{k} {r[k]}" for k in ("orientation", "level", "aero", "restitution") if r.get(k) is not None)
            rows.append([gname.replace("_", " "), r["case"], r["history"].split(":")[0], f"{r['theta0_deg']:g}", extra or "—", "yes" if r["deployed_and_seated"] else "no",
                         f(r.get("largest_fold_after_release_deg"), 1), r["final_state"].replace("_", " "), f(r["final_angle_deg"], 1), f(r["shaft_torque_peak_nm"], 3)])
    out += table(["Group", "Case", "History", "Start angle [°]", "Varied", "Deployed and seated", "Largest fold after leaving the open stop [°]", "Final state",
                  "Final angle [°]", "Peak shaft torque [N·m]"], rows)
    sp = d["spring"]
    out += ["### Return spring toward folded", "", sp["statement"].capitalize() + ".", ""]
    rows = []
    for w in sp["windows"]:
        if w["low_rpm"] != 0.0 or w["stiffness_nm_per_rad"] != sp["chosen"]["stiffness_nm_per_rad"]:
            continue
        rows.append([w["level"], w["contact"].replace("_", " "), f(1e3 * w["preload_torque_min_nm"], 2), f(1e3 * w["preload_torque_max_nm"], 1), "yes" if w["exists"] else "**no**"])
    out += table(["Friction", "Contact", "Torque needed at the folded stop to close at rest [N·mm]", "Largest torque at the folded stop that still opens at the reference speed [N·mm]",
                  "Window"], rows)
    ch = sp["chosen"]
    out += [f"Example run (not a selected part): {1e3 * ch['stiffness_nm_per_rad']:g} mN·m/rad, {1e3 * ch['preload_torque_nm']:.2f} N·mm at the folded stop, "
            f"{1e3 * ch['deployed_torque_nm']:.2f} N·mm deployed; {ch['why']}. States without a window: {', '.join(s.replace('_', ' ') for s in ch['states_without_a_window'])}.", ""]
    rows = []
    for name, m in d["matrix_summary"].items():
        if name.startswith("return_spring"):
            rows.append([name.split("__")[1], f"{m['deployed_and_seated']} / {m['runs']}", f"{m['release_rpm_min']:.0f} to {m['release_rpm_max']:.0f}",
                         f"{m['closed_at_the_end']} / {m['runs']}", f"{1e3 * m['impact_energy_peak_j']:.1f}"])
    out += table(["History with the example spring (both shaft orientations)", "Deployed and seated", "Left the open stop at [rpm]", "Folded at the end", "Largest impact energy [mJ]"], rows)
    bad = [r["case"] for r in groups.get("return_spring", []) if not r["deployed_and_seated"]]
    if bad:
        out += ["Not deployed with the example spring: " + ", ".join(f"`{c}`" for c in bad) + ".", ""]
    out += ["### Two blades with unequal friction (independent runs on one history)", ""]
    rows = [[p["case"], p["orientation"].replace("_", " "), p["spring"].replace("_", " "), f(p["max_angle_difference_deg"], 1), f"{p['final_angle_deg'][0]:g} / {p['final_angle_deg'][1]:g}",
             f(1e6 * p["max_unbalance_kg_m"], 0), f(p["max_unbalance_force_n"], 3)] for p in d["blade_pairs"]]
    out += table(["History", "Shaft", "Spring", "Largest angle difference [°]", "Final angles [°]", "Largest static unbalance [g·mm]", "Largest unbalance force [N]"], rows)
    out += [f"Blade A: {d['blade_pairs'][0]['blade_a']}; blade B: {d['blade_pairs'][0]['blade_b']}. {d['blade_pairs'][0]['statement'].capitalize()}.", ""]
    c = d["checks"]
    moving = [r["case"] for r in d["runs"] if r["final_state"] == "free"]
    out += ["### Checks", "", f"Runs resolved {c['runs_resolved']}, unresolved {c['runs_unresolved']} (a run is unresolved when the integration fails; "
            f"{len(moving)} resolved run{'s' if len(moving) != 1 else ''} end{'' if len(moving) != 1 else 's'} with the blade still free, neither seated nor stuck"
            + (": " + ", ".join(f"`{m}`" for m in moving) if moving else "") + f"). Largest relative energy-work residual {c['energy_relative_residual_max']:.1e} "
            f"({c['energy_residual_abs_max_j']:.1e} J). Tolerance halved on {len(c['refinement'])} runs: " +
            "; ".join(f"`{r['case']}` same event sequence {'yes' if r['same_event_sequence'] else 'NO'}, event times within {r['max_event_time_change_s']:.1e} s, "
                      f"{'passed' if r['passed'] else 'FAILED'}" for r in c["refinement"]) + ".", ""]
    cmp_ = d["comparison_with_design_record"]
    out += [f"Against the design record's own static values (another code path): outer mass {cmp_['outer_mass_g'][0]:.3f} / {cmp_['outer_mass_g'][1]:.3f} g, seating torque with "
            f"the reference aerodynamic moment {1e0 * cmp_['seating_torque_with_reference_aero_nmm'][0]:.1f} / {cmp_['seating_torque_with_reference_aero_nmm'][1]:.1f} N·mm, pin force "
            f"across the pin {cmp_['pin_force_across_pin_n'][0]:.2f} / {cmp_['pin_force_across_pin_n'][1]:.2f} N. {cmp_['what'].capitalize()}.", ""]
    return out


def fold(key):
    out = ["## Fold end", ""]
    rows = []
    for k in dict.fromkeys(("A1", key, "B4")):
        d = load(f"fold_limit_{k}.json")
        if d is None:
            rows.append([k, "missing", "", "", ""])
            continue
        c = (d.get("common_solids_one_degree_past_first_contact") or [{}])[0]
        rows.append([k, f(d["last_clear_deg"], 3), f(d["first_contact_deg"], 3), c.get("layer", "—"),
                     f"{c['radius_over_wall_radius'][0]:.3f} to {c['radius_over_wall_radius'][1]:.3f}" if c else "—"])
    out += table(["Design", "Last clear [°]", "First contact [°]", "Where", "Radius from the pin / wall radius"], rows)
    d = load(f"fold_limit_{key}.json")
    if d:
        out += [f"Required clearance {d['required_clearance_mm']:g} mm along the path ({d['required_clearance_basis']}). {d['clearance'].capitalize()}. "
                f"Limits: {'; '.join(d['limits'])}.", ""]
        out += ["Common volume by fold angle (bisection; noise floor " + f"{d['noise_floor_mm3']:g} mm³): " +
                ", ".join(f"{r['deg']:.4f}° {r['common_mm3']:.2e}" for r in d["common_volume_by_angle"] if r["deg"] >= 86.0) + " mm³.", ""]
    e = load(f"envelope_{key}.json")
    if e:
        out += ["## Packed envelope by fold angle (both outer blades folded alike)", "", e["what"].capitalize() + ".", ""]
        yes, pc = lambda x: "yes" if x else "no", lambda r, k: f"{r['against_87deg_percent'][k]:+.2f}" if "against_87deg_percent" in r else "private"      # noqa: E731
        out += table(["Fold [°]", "Length as at 87°", "Radius about the rotor axis as at 87°", "Plan area smaller than at 87°", "Length against 87° [%]", "Width against 87° [%]",
                      "Height against 87° [%]", "Plan area against 87° [%]", "Beyond first contact"],
                     [[f"{r['fold_deg']:g}", yes(r["length_unchanged_from_87deg"]), yes(r["radius_unchanged_from_87deg"]), yes(r["plan_area_smaller_than_at_87deg"]),
                       pc(r, "length"), pc(r, "width"), pc(r, "height"), pc(r, "plan_area"), yes(r["beyond_first_contact"])] for r in e["rows"]])
        out += ["Sizes in millimetres are withheld: " + e["withheld"]["reason"] + ". \"private\": " + e["withheld"]["full_record"] + ".", ""]
    return out


def hub(key):
    d = load(f"hub_{key}.json")
    if d is None:
        return [f"`hub_{key}.json` is missing.", ""]
    out = ["## Hub and inner-blade root", "", f"{d['layout'].capitalize()}. {d['why_modular'].capitalize()}.", ""]
    s, c, h = d["shank"], d["collar"], d["hub"]
    out += [f"Shank Ø{s['diameter_mm']:g} from radius {s['from_radius_mm']:g} to {s['socket_to_radius_mm']:g} mm, spar to radius {s['spar_to_radius_mm']:g} mm; collar "
            f"Ø{c['diameter_mm']:g} × {c['length_mm']:g} with a {c['flat_depth_mm']:g} mm flat (shoulder {c['shoulder_area_mm2']:.0f} mm²); hub Ø{h['diameter_mm']:g} × "
            f"{h['height_mm']:g}, split {h['split']}, socket clearance {h['socket_clearance_on_radius_mm']:g} mm on the radius, clamp {h['clamp']['count']} × {h['clamp']['bolt']} on "
            f"Ø{h['clamp']['circle_mm']:g}. Motor interface: {d['motor_interface']['status']}.", ""]
    m = d["mass_g"]
    out += table(["Part", "Mass [g]"], [[k.replace("_", " "), f(v, 1)] for k, v in m.items()])
    out += ["Overlap volumes [mm³]: " + "; ".join(f"{k} {v:g}" for k, v in d["overlap_mm3"].items()) + ".", ""]
    hc = d.get("holes_against_the_roots_mm3")
    if hc:
        out += [f"Screw paths ({hc['what']}): motor " + ", ".join(f"{a} {v:.1f}" for a, v in hc["motor"].items()) + "; clamp "
                + ", ".join(f"{a} {v:.1f}" for a, v in hc["clamp"].items()) + f" mm³. {hc['verdict'].capitalize()}.", ""]
    rows = []
    for name, hc in d["hand_checks"].items():
        rows.append([name, f(hc["rpm"], 0), f(hc["centrifugal_force_n"], 0), f(hc["collar_shoulder_bearing_mpa"], 1), f(hc["shank_combined_mpa"], 1),
                     f(hc["utilisation_in_plane_with_safety_factor"], 2), f(hc["utilisation_across_layers_with_safety_factor"], 2)])
    out += table(["Speed", "rpm", "Centrifugal force of one blade [N]", "Collar shoulder bearing [MPa]", "Shank tension + bending [MPa]", "Utilisation, in plane", "Utilisation, across layers"], rows)
    out += ["Hand calculations on nominal sections with the screening allowables and safety factor; no contact solution of the socket, no fatigue, no print defects.", ""]
    return out


def pivot():
    from pyfoldable.prototype import clevis_kit
    hw = clevis_kit.PIVOT_HARDWARE["S5C"]
    fl = clevis_kit.pivot_float("S5C", hole_diameter_mm=8.2)
    out = ["## Pivot S5C", ""]
    rows = []
    for part in ("sleeve", "washer", "screw", "nut"):
        p = hw[part]
        dims = ", ".join(f"{k.replace('_mm', '').replace('_', ' ')} {v}" for k, v in p.items() if k not in ("source", "note") and not isinstance(v, dict))
        rows.append([part, dims, p.get("source", "—"), p.get("note", "")])
    out += table(["Part", "Sizes [mm]", "Read on", "Note"], rows)
    out += [hw["retention"].capitalize() + ".", ""]
    out += table(["Clearance on the radius [mm]", "Nominal", "Largest"],
                 [["sleeve in the Ø8.2 hole", f(fl["sleeve_in_hole_mm"], 3), f(fl["sleeve_in_hole_mm"], 3)],
                  ["screw in the sleeve", f(fl["screw_in_sleeve_mm"]["nominal"], 3), f(fl["screw_in_sleeve_mm"]["largest"], 3)],
                  ["washer on the screw", f(fl["washer_on_screw_mm"]["nominal"], 3), f(fl["washer_on_screw_mm"]["largest"], 3)],
                  ["washer centre from the hole centre (sum)", f(fl["washer_offset_from_hole_centre_mm"]["nominal"], 3), f(fl["washer_offset_from_hole_centre_mm"]["largest"], 3)],
                  [f"flat seat ring left outside the washer's rim (seat radius {fl['seat_radius_mm']:g})", f(fl["rim_margin_in_seat_ring_mm"]["nominal"], 3),
                   f(fl["rim_margin_in_seat_ring_mm"]["least"], 3)]])
    se = fl["sleeve_end"]
    out += [f"\"Largest\": the screw at its smallest major diameter and the washer's bore at its upper limit; the sleeve and the printed hole at nominal. "
            f"The washer's hole can reach past the sleeve's bore by {se['washer_hole_past_the_sleeve_bore_mm']['nominal']:.2f} mm (nominal) and "
            f"{se['washer_hole_past_the_sleeve_bore_mm']['largest']:.2f} mm (largest) on one side: of the sleeve's {se['ring_width_mm']:.2f} mm end ring "
            f"{se['bearing_width_at_the_worst_point_mm']['nominal']:.2f} and {se['bearing_width_at_the_worst_point_mm']['least']:.2f} mm bear on the washer there. "
            f"Not included: {fl['not_included']}.", ""]
    return out


def fe():
    out = ["## Contact solutions (short joint under the rotor load case of its own design)", ""]
    found = False
    for p in sorted((HERE / "candidates").glob("*/fe_summary.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        found = True
        out += [f"### `{p.parent.name}`", "", f"Joint `{d['joint_sha256'][:12]}`, specimen `{d['specimen_sha256'][:12]}`; safety factor {d['safety_factor']:g}, exploratory "
                f"allowables {d['exploratory_allowables']['in_plane_mpa']:g} MPa in plane and {d['exploratory_allowables']['interlayer_mpa']:g} MPa across the layers.", ""]
        rows = []
        for r in d["runs"]:
            g = ((r.get("utilisation") or {}).get("governing") or {}) if isinstance(r.get("utilisation"), dict) else {}
            counted = r["label"] in d.get("counted", [])
            rows.append([r["label"], "yes" if counted else "**no**", f(g.get("utilisation_with_safety_factor"), 3) + ("" if counted else " (not evidence)"),
                         f"{g.get('criterion', '—').replace('_', ' ')} at {g.get('zone', '—').replace('_', ' ')}", f(g.get("mpa"), 2),
                         "; ".join(r.get("reasons") or []) or (r.get("error") or "")[:90]])
        out += table(["Run", "Counted (solver converged and every load check passed)", "Largest utilisation with the safety factor", "Governing", "Stress [MPa]",
                      "Why not counted"], rows)
        ms = {k: v for k, v in (d.get("mesh_studies") or {}).items() if isinstance(v, dict) and "verdict" in v}
        verdicts = sorted({v["verdict"] for v in ms.values()})
        out += [f"Mesh studies: {len(ms)} quantities, verdicts: {', '.join(verdicts) or '—'}. " + "A value below an allowable is not convergence. Not assessed: "
                + "; ".join(d.get("not_assessed", [])) + ".", ""]
    if not found:
        out += ["No contact solution summary is stored in `candidates/`.", ""]
    return out


def main(argv):
    key = argv[1] if len(argv) > 1 else "B3"
    out = [f"# Tables of revision {key}", "", "Written by `tools/tables.py` from the JSON files of this record. **Calculated and drawn values; nothing printed, measured or "
           "run on a motor.** Assumed inputs are named where they enter.", ""]
    out += fold(key) + cycle(key) + pivot() + hub(key) + fe()
    (HERE / f"TABLES_{key}.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"TABLES_{key}.md", len(out), "lines")


if __name__ == "__main__":
    main(sys.argv)
