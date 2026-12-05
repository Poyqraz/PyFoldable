"""Tables of ``AERO_NOTES.md``, built from this folder's JSON files only (used by ``write_notes.py``)."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
MARK = {"complete": "", "bridged": " †", "clamped": " (clamped)", "not covered": ""}


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def f(v, n=2, sign=False):
    return "–" if v is None else f"{v:+.{n}f}" if sign else f"{v:.{n}f}"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows)])


def surface(c, side) -> str:
    u = c[f"{side}_surface_converged_direct_runs"]
    op = u["open_separation_from_x_min_max"]
    return f"{u['attached']} / {u['reattached']} / {u['open_to_te']}" + (f" (from x/c {f(op[0])} … {f(op[1])})" if op else "")


def sensitivity(s) -> list:
    out = ["## Table S1. Stored failed cells: every attempt (`xfoil_sensitivity.json`, `summary.cells`)", ""]
    rows = []
    for c in s["summary"]["cells"]:
        if c["stored"]["usable"] is not False:
            continue
        rows.append([f"×{c['scale']:g}", f"{c['reynolds']:.0f}", f"{c['alpha_deg']:g}", c["converged_pinned_adapter"], c["converged_direct_non_pinned"],
                     "–" if not c["cl"] else f"{f(c['cl']['min'], 3)} … {f(c['cl']['max'], 3)}",
                     "–" if not c["cd"] else f"{f(c['cd']['min'], 4)} … {f(c['cd']['max'], 4)}",
                     "–" if not c["converged"] else surface(c, "upper"), "–" if not c["converged"] else surface(c, "lower")])
    out += [table(["Scale", "Re", "α [°]", "Converged, pinned route", "Converged, direct non-pinned", "cl of converged attempts",
                   "cd of converged attempts", "Upper surface: attached / reattached / open to TE", "Lower surface: same"], rows), "",
            "Surface columns: skin-friction sign in the converged direct (non-pinned) runs only.", ""]
    out += ["## Table S2. Cells stored as converged: spread over all attempts (`summary.cells`)", ""]
    rows = []
    for c in s["summary"]["cells"]:
        if c["stored"]["usable"] is not True or c["scale"] == 1.5:
            continue
        rows.append([f"×{c['scale']:g}", f"{c['reynolds']:.0f}", f"{c['alpha_deg']:g}", f"{f(c['stored']['cl'], 3)} / {f(c['stored']['cd'], 4)}",
                     f"{c['converged']}/{c['attempts']}", f"{f(c['cl']['min'], 3)} … {f(c['cl']['max'], 3)}",
                     f"{f(c['cd']['min'], 4)} … {f(c['cd']['max'], 4)}", surface(c, "upper"), surface(c, "lower")])
    out += [table(["Scale", "Re", "α [°]", "Stored cl / cd", "Converged", "cl min … max", "cd min … max",
                   "Upper surface: attached / reattached / open to TE", "Lower surface: same"], rows), "",
            "The ×1.5 section's rows are in the JSON (same layout).", ""]
    out += ["## Table S3. Converged points by setting, over the seven compared angles (`summary.convergence_by_setting_over_compared_angles`)", ""]
    rows = [[axis, k, f"{v['converged']}/{v['attempts']}", f"{v['converged_at_stored_failed_cells']}/{v['attempts_at_stored_failed_cells']}"]
            for axis, d in s["summary"]["convergence_by_setting_over_compared_angles"].items() for k, v in d.items()]
    out += [table(["Setting", "Value", "Converged, all cells", "Converged, stored failed cells"], rows), ""]
    return out


def coverage(r) -> list:
    out = ["## Table R0. Polar cells per zone station (`rotor_comparison.json`, `polar_coverage`)", ""]
    rows = []
    for name in ("reference", "CT4"):
        for a in r["polar_coverage"][name]["anchors"]:
            lo = {m: (min(g) if g else None) for m, g in a["reynolds_by_mach"].items()}
            rows.append([name, f(a["radius_mm"], 1), f(a["chord_mm"], 1), f(a["scale"], 3), f(100 * a["thickness_ratio"], 1),
                         f"{a['complete_cells']}/{a['planned_cells']}",
                         " / ".join("–" if lo[m] is None else f"{lo[m] / 1e3:.0f}k" for m in sorted(lo, key=float))])
    out += [table(["Blade", "r [mm]", "Chord [mm]", "Scale", "t/c [%]", "Complete cells", "Lowest complete Re at M 0 / 0.15 / 0.30"], rows), ""]
    rows = [[n, str(v["zone_families"]), f"{v['complete_cells']}/{v['planned_cells']}", f"{100 * v['complete_cells'] / v['planned_cells']:.0f} %",
             ", ".join(v["anchors_without_any_complete_cell"]) or "none"] for n, v in r["polar_coverage"].items()]
    out += [table(["Blade", "Zone stations", "Complete cells", "Share", "Stations with no complete cell"], rows), ""]
    return out


def grid(r, key, title, names) -> list:
    out = [f"## {title}", ""]
    for bounds, label in (("error", "fail-closed"), ("clamp", "clamp diagnostic, not fail-closed")):
        rows = []
        for d in r[key]:
            if d["bounds"] != bounds or d["design"] not in names or (bounds == "clamp" and d["J"] > 0.1) or (bounds == "error" and d["J"] < 0.2):
                continue
            if not d["both_usable"]:
                why = d["reason"].replace("BEMRotorElementError: ", "")[:130] or "a converged annulus state is clamped"
                rows.append([d["design"], f"{d['rpm']:.0f}", f"{d['J']:g}", "not covered", "", "", "", "", "",
                             f"blade {d['coverage']}, base {d['coverage_against']}: {why}"])
                continue
            mark = " †" if d["rests_on_bridged_cells"] else ""
            eff = (f"{f(d['figure_of_merit'], 3)} / {f(d['figure_of_merit_against'], 3)}" if d["J"] == 0 else
                   f"{f(d['eta'], 3)} / {f(d['eta_against'], 3)}")
            rows.append([d["design"], f"{d['rpm']:.0f}", f"{d['J']:g}", f"{f(d['thrust_n'])} / {f(d['thrust_n_against'])}",
                         f(d["d_thrust_pct"], 1, True) + mark, f"{f(d['power_w'], 1)} / {f(d['power_w_against'], 1)}",
                         f(d["d_power_pct"], 1, True) + mark, f"{f(1e3 * d['torque_nm'], 1)} / {f(1e3 * d['torque_nm_against'], 1)}", eff,
                         f"{d['bridged_brackets_in_zone']} / {d['bridged_brackets_in_zone_against']}; ×{f(d['widest_reynolds_bridge_ratio'])} / ×{f(d['widest_reynolds_bridge_ratio_against'])}"])
        out += [f"**{label}**", "", table(["Blade", "RPM", "J", "Thrust / base [N]", "ΔT [%]", "Shaft power / base [W]", "ΔP [%] (= ΔQ)", "Torque / base [mN·m]",
                                           "FM (J = 0) or η / base", "Bridged zone brackets blade / base; widest Reynolds bridge"], rows), ""]
    return out


def state(r) -> list:
    rows = []
    for x in r["rows"]:
        if x["design"] != "CT4" or not ((x["bounds"] == "error" and x["J"] >= 0.2) or (x["bounds"] == "clamp" and x["J"] <= 0.1)):
            continue
        tier = "fail-closed" if x["bounds"] == "error" else "clamp diagnostic"
        if x["status"] != "ok":
            rows.append([f"{x['rpm']:.0f}", f"{x['J']:g}", tier, "failed", "", "", "", "", x["reason"].replace("BEMRotorElementError: ", "")[:130]])
            continue
        wide = max((c for c in x["bridged_cells"] if c[1] == "reynolds"), key=lambda c: c[3] / c[2], default=None)
        cells = "none" if wide is None else f"{wide[0]}, Re {wide[2] / 1e3:.0f}k to {wide[3] / 1e3:.0f}k"
        rows.append([f"{x['rpm']:.0f}", f"{x['J']:g}", tier, x["coverage"], f"{f(x['zone_alpha_deg'][0], 1)} … {f(x['zone_alpha_deg'][1], 1)}",
                     f"{x['zone_reynolds'][0] / 1e3:.0f}k … {x['zone_reynolds'][1] / 1e3:.0f}k", f"{f(x['zone_mach'][0])} … {f(x['zone_mach'][1])}",
                     f"{x['bridged_brackets_in_zone']} in the zone, {x['bridged_brackets']} in all", cells])
    return ["## Table R1b. CT4 blade: state of the zone's annuli and the bridged polar brackets (`rows`)", "",
            table(["RPM", "J", "Tier", "Coverage", "Zone α [°]", "Zone Re", "Zone Mach", "Bridged brackets", "Widest bridge (family, Mach row, cells used)"], rows), "",
            "A clamped row is listed for its state only; it gives no rotor number. Every bridged bracket is in `rows[].bridged_cells`.", ""]


def profile(r) -> list:
    rows = []
    for d in r["deltas_against_reference"]:
        if d["design"] == "CT4" and d["both_usable"] and ((d["bounds"] == "error" and d["J"] >= 0.2) or (d["bounds"] == "clamp" and d["J"] <= 0.1)):
            rows.append([f"{d['rpm']:.0f}", f"{d['J']:g}", "fail-closed" if d["bounds"] == "error" else "clamp diagnostic",
                         f(d["d_power_pct"], 1, True), f(d["d_profile_power_pct"], 1, True), f(d["d_profile_power_pct_of_total_power"], 1, True),
                         f"{100 * d['profile_share_of_power_against']:.0f} % / {100 * d['profile_share_of_power']:.0f} %",
                         "†" if d["rests_on_bridged_cells"] else ""])
    return ["## Table R3. CT4 against reference: total shaft power and its profile-drag part (`deltas_against_reference`)", "",
            table(["RPM", "J", "Tier", "Δ total shaft power [%]", "Δ profile power [%]", "Δ profile power as % of reference total",
                   "Profile share of power, reference / CT4", "Bridged"], rows), ""]


def equal(r, names) -> list:
    rows = []
    for e in r["equal_thrust"]:
        if e["design"] not in names:
            continue
        if e.get("status") != "ok":
            rows.append([e["design"], f"{e['speed_m_s']:g}", f"{e['reference_rpm']:.0f}", "not covered", "", "", "", e.get("reason", "")[:80]])
            continue
        rows.append([e["design"], f"{e['speed_m_s']:g}", f"{e['reference_rpm']:.0f}", f(e["thrust_n"]), f"{e['rpm']:.0f} ({f(100 * (e['rpm_ratio'] - 1), 1, True)} %)",
                     f"{f(e['power_w'], 1)} ({f(100 * (e['power_ratio'] - 1), 1, True)} %)",
                     "–" if "power_ratio_against_CT4" not in e else f(100 * (e["power_ratio_against_CT4"] - 1), 1, True),
                     f"{e['bridged_brackets_in_zone']}; ×{f(e['widest_reynolds_bridge_ratio'])}"])
    out = ["## Table R4. Equal thrust at equal forward speed, `aero.rpm_for_thrust`, fail-closed (`equal_thrust`)", "",
           table(["Blade", "V [m/s]", "Reference RPM", "Thrust [N]", "RPM (against reference)", "Shaft power [W] (against reference)",
                  "Power against CT4 [%]", "Bridged zone brackets; widest Reynolds bridge"], rows), ""]
    rows = []
    for e in r["static_equal_thrust_clamp_diagnostic"]:
        if e["design"] not in names:
            continue
        if e.get("status") != "ok":
            rows.append([e["design"], f"{e['reference_rpm']:.0f}", "not covered", "", "", "", "", e.get("reason", "")])
            continue
        rows.append([e["design"], f"{e['reference_rpm']:.0f}", f(e["thrust_n"]), f"{e['rpm']:.0f} ({f(100 * (e['rpm_ratio'] - 1), 1, True)} %)",
                     f"{f(e['power_w'], 1)} ({f(100 * (e['power_ratio'] - 1), 1, True)} %)", f"{f(e['figure_of_merit'], 3)} / {f(e['reference_figure_of_merit'], 3)}",
                     "–" if "power_ratio_against_CT4" not in e else f(100 * (e["power_ratio_against_CT4"] - 1), 1, True),
                     f"{e['bridged_brackets_in_zone']} / {e['reference_bridged_brackets_in_zone']}"])
    out += ["## Table R5. Equal static thrust, clamp diagnostic with own bisection, not fail-closed (`static_equal_thrust_clamp_diagnostic`)", "",
            table(["Blade", "Reference RPM", "Thrust [N]", "RPM (against reference)", "Shaft power [W] (against reference)", "FM blade / reference",
                   "Power against CT4 [%]", "Bridged zone brackets blade / reference"], rows), ""]
    return out


def options(v, r) -> list:
    rows = []
    for n, x in v["variants"].items():
        c = r["polar_coverage"].get(n, {})
        rows.append([n, "–" if n == "reference" else f(x["knuckle_thickness_mm"], 1), f"{100 * (x['chord_factor'] - 1):.0f}", f(x["max_scale"], 3), f(100 * x["max_thickness_ratio"], 1),
                     f(100 * x["max_thickness_ratio_minus_CT4"], 1, True), f(x["max_thickness_mm"], 2), f(x["affected_span_mm"], 1),
                     f(x["span_thickness_ratio_over_0p20_mm"], 1), f(x["span_thickness_ratio_over_0p15_mm"], 1),
                     f"{c.get('complete_cells', 0)}/{c.get('planned_cells', 0)}"])
    out = ["## Table O1. Geometry of the options (`zone_variants.json`) and their polar coverage (`rotor_comparison.json`)", "",
           table(["Blade", "Knuckle [mm]", "Zone chord [+%]", "Largest scale", "Largest t/c [%]", "Against CT4 [points]", "Largest thickness [mm]",
                  "Affected span [mm]", "Span with t/c > 20 % [mm]", "Span with t/c > 15 % [mm]", "Complete polar cells"], rows), ""]
    d = v["variants"]["CT4"]["section_middle_off_plane_mm"]
    out += ["Drift of the section's middle off the hinge plane at CT4's stations (`variants.CT4.section_middle_off_plane_mm`): "
            + ", ".join(f"v = {k} mm: {f(x, 3, True)} mm" for k, x in d.items()) + ".", ""]
    s = v["strength_context_from_candidates_json"]
    rows = [[n, f(x["knuckle_thickness_mm"], 1), f(x["tongue_mm"], 1), f(x["cheek_mm"], 2), f(x["sections_mm2"]["cheek_net"], 1), f(x["sections_mm2"]["tongue_neck"], 1),
             f(x["matched_load_stress_mpa"]["cheek_root"], 1), f(x["matched_load_stress_mpa"]["bearing_cheeks"], 1), f(x["matched_load_stress_mpa"]["bearing_tongue"], 1),
             f"{x['lowest_hand_row']['key']} {x['lowest_hand_row']['rpm']:.0f}"] for n, x in s.items()]
    out += ["## Table O2. Strength context of the thinner knuckles, copied from the stored `candidates.json` (`strength_context_from_candidates_json`)", "",
            table(["Candidate", "Knuckle [mm]", "Tongue [mm]", "Cheek [mm]", "Cheek net section [mm²]", "Tongue neck [mm²]", "Cheek root, matched load [MPa]",
                   "Cheek bearing, matched load [MPa]", "Tongue bearing, matched load [MPa]", "Lowest hand row [RPM]"], rows), ""]
    return out
