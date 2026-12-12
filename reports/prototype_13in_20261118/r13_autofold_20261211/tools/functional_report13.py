"""Functional-folding report (owner-private outputs; owner's task of 2026-12-12, sections 1-3).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/functional_report13.py screen   # rank, write finalists
    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/functional_report13.py report   # every set that exists
    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/functional_report13.py public   # the tracked summary

Pairs: both blades (one symmetric run on a vertical shaft); a pair passes a criterion only when both blades do, fails when either
fails, else is UNRESOLVED; never an average. A blade's verdict at band level L is the functional verdict with the 90 deg band
replaced by L (deployment, holding, restart and the energy check unchanged); 'exact' is seated contact at the zero-speed stop.

Section 1 decomposition, on the earlier main set's laws and cases (functional_matched_old.jsonl, run again with the 1 rpm columns):
  old  the earlier requirement (exact seating, 1 rpm stop) as stops_main_pairs.json records it, checked against the rerun's own;
  (a)  the band 90-95 at the old 1 rpm reference: what accepting near-folded geometry changes;
  (b)  the band 90-95 at the solved zero-speed stop on the continuous trajectory: what the reference change adds;
  (c)  the same matched cases under a different law (the matched set's stop-only twins and the screen's policies on the cases
       both grids share): what a control change does, with pair IDs for every transition.
Screen ranking (no hindsight: the rule is fixed before the final grid): pairs passing at 15 deg, then over 5-20 deg, then fewer
failures, then the lower peak brake torque; the best two become the finalists.
"""
import csv
import json
import sys

import numpy as np
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional13 as f13  # noqa: E402
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402

LEVELS = ("90", "92", "93", "94")
TILTS = (0, 5, 10, 15, 20, 90)
OUT = m13.PRIV / "functional_report"


def load(name):
    """The rows of a set, or None. A set still being written may end in a partial line: that last line is left out; a bad line
    anywhere else is an error."""
    p = m13.PRIV / name
    if not p.exists():
        return None
    lines = [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = []
    for i, x in enumerate(lines):
        try:
            rows.append(json.loads(x))
        except json.JSONDecodeError:
            if i != len(lines) - 1:
                raise
    return rows


def expected_runs(name):
    """How many runs a complete set has (the case list); None when it cannot be built (refine needs the final grid)."""
    try:
        return len(f13.cases(name))
    except (FileNotFoundError, KeyError):
        return None


def blade_level(r, level, ref="zero"):
    """One blade's functional verdict with the 90 deg band replaced by the given level: an unresolved solve or an unclosed
    energy balance is UNRESOLVED whatever else holds (never a pass or a physical failure); then FAIL > UNRESOLVED > PASS."""
    if r.get("solver_status") != "resolved" or r.get("f_energy") != "PASS":
        return "UNRESOLVED"
    band = r.get(f"band{level}_verdict" + ("" if ref == "zero" else "_1rpm")) or "UNRESOLVED"
    need = [r.get("f_deploy"), r.get("f_hold"), band] + ([r["f_restart"]] if r.get("f_restart") else [])
    if "FAIL" in need:
        return "FAIL"
    return "UNRESOLVED" if ("UNRESOLVED" in need or None in need) else "PASS"


def passlike(v):
    """The earlier requirement's passing label ('PASS_SIMULATION_WITHIN_STATED_ENVELOPE') read as PASS."""
    return "PASS" if isinstance(v, str) and v.startswith("PASS") else (v or "UNRESOLVED")


def combine(vs):
    return "FAIL" if "FAIL" in vs else "PASS" if all(v == "PASS" for v in vs) else "UNRESOLVED"


def pairs(rows, strict=True):
    """pair_id -> pair record with every criterion. strict=False skips a pair with one blade only (a set still being written)."""
    groups = defaultdict(dict)
    for r in rows:
        groups[r["pair_id"]][r["blade"]] = r
    out = {}
    for pid, g in groups.items():
        m = [g["both"]] if "both" in g else [g[k] for k in ("1", "2") if k in g]
        if "both" not in g and len(m) != 2:
            if not strict:
                continue
            raise ValueError(f"{pid}: needs blades 1 and 2")
        first = m[0]
        rec = {"pair_id": pid, "policy": first["policy"], "case_key": first["case_key"], "beta_deg": first["beta_deg"], "psi0_deg": first["psi0_deg"],
               "level": first["level"], "contact": first["contact"], "restitution": first["restitution"], "variant": first.get("variant"),
               "old_requirement": combine([passlike(x.get("requirement")) for x in m]),
               "exact": combine([x.get("f_exact_zero") or "UNRESOLVED" for x in m]),
               "classes": sorted({x.get("functional_class") or "unresolved" for x in m if blade_level(x, "90") != "PASS"}),
               "least_angle_deg": min((x.get("least_angle_in_dwell_deg") for x in m if x.get("least_angle_in_dwell_deg") is not None), default=None),
               "angle_at_stop_deg": [x.get("angle_at_zero_stop_deg") for x in m],
               "angular_speed_at_stop_rad_s": [x.get("angular_speed_at_zero_stop_rad_s") for x in m],
               "settle_rel_stop_s": max((x.get("last_event_rel_stop_s") or 0.0 for x in m), default=None),
               "largest_reopening_deg": max((x.get("largest_reopening_after_band_entry_deg") or 0.0 for x in m), default=None),
               "moving_at_dwell_end": any(bool(x.get("moving_at_dwell_end")) for x in m), "ids": [x["id"] for x in m]}
        for L in LEVELS:
            rec[f"band{L}"] = combine([blade_level(x, L) for x in m])
            if any(f"band{L}_verdict_1rpm" in x for x in m):
                rec[f"band{L}_1rpm"] = combine([blade_level(x, L, "1rpm") for x in m])
        a = [x.get("angle_at_zero_stop_deg") for x in m]
        rec["asymmetry_at_stop_deg"] = (abs(a[0] - a[1]) if None not in a else None) if len(a) == 2 else (0.0 if a[0] is not None else None)
        out[pid] = rec
    return out


def counts(prs, key="band90", by="beta_deg"):
    c = defaultdict(Counter)
    for p in prs.values():
        c[p[by]][p[key]] += 1
    return {k: dict(v) for k, v in sorted(c.items(), key=lambda kv: str(kv[0]))}


def with_refined(prs, final_rows):
    """The final grid's pairs with the refined verdicts in place of its borderline pairs, and how many were replaced. Only a
    complete refine set is applied (a partial one is not); one built from other final rows is an error, not a silent merge."""
    ref = load("functional_refine.jsonl")
    if not ref or len(ref) != expected_runs("refine"):
        return prs, 0
    by_id = {r["id"]: r for r in final_rows}
    stale = [r["id"] for r in ref if r.get("refines") and
             (by_id.get(r["refines"], {}).get("pair_id"), by_id.get(r["refines"], {}).get("blade")) != (r.get("pair_id"), r.get("blade"))]
    if stale:
        raise SystemExit(f"functional_refine.jsonl does not refine these final rows ({len(stale)}, first {stale[0]}): run the refine set again")
    rp = {k: v for k, v in pairs(ref).items() if k in prs}               # midpoints have no final pair: they feed the midpoint table only
    return {**prs, **rp}, len(rp)


def old_reference():
    """The earlier main set's pairs: [pairs, requirement PASS, diagnostic YES] per tilt (the owner's table)."""
    old = json.loads((m13.PRIV / "stops_main_pairs.json").read_text(encoding="utf-8"))
    t = defaultdict(lambda: [0, 0, 0])
    for p in old:
        b = p["beta_deg"]
        t[b][0] += 1
        t[b][1] += passlike(p["requirement"]) == "PASS"
        t[b][2] += p["diagnostic_both_within_5deg_before_stop"] == "YES"
    return old, {b: v for b, v in sorted(t.items())}


def old_key(p):
    tau = p["tau_b"]
    pol = "coast" if tau is None else f"linear {tau:g} s, cuts braked"
    ck = f"b{p['beta_deg']:g}/psi{p['psi0_deg']:g}/{p['level']}/{p['contact']}/e{p['restitution']:g}" if p["beta_deg"] else \
        f"b0/{p['level']}/{p['contact']}/e{p['restitution']:g}"
    return f"{pol}|{ck}"


def transitions(prs_from, key_from, prs_to, key_to, ids):
    t = defaultdict(list)
    for pid in ids:
        a, b = prs_from[pid][key_from], prs_to[pid][key_to]
        if a != b:
            t[f"{a} -> {b}"].append(pid)
    return {k: {"count": len(v), "pair_ids": sorted(v)} for k, v in sorted(t.items())}


def decomposition(report):
    old, table = old_reference()
    report["old_reference_table"] = {str(b): {"pairs": v[0], "requirement_pass": v[1], "diagnostic_within_5deg": v[2]} for b, v in table.items()}
    rows = load("functional_matched_old.jsonl")
    if rows is None:
        report["decomposition"] = "functional_matched_old.jsonl not run yet"
        return
    prs = pairs(rows)
    oldp = {old_key(p): p for p in old}
    common = sorted(set(oldp) & set(prs))
    agree = sum(passlike(oldp[k]["requirement"]) == prs[k]["old_requirement"] for k in common)
    dec = {"pairs_in_both": len(common), "old_pairs": len(oldp), "rerun_pairs": len(prs),
           "old_requirement_reproduced": {"agree": agree, "differ": [k for k in common if passlike(oldp[k]["requirement"]) != prs[k]["old_requirement"]][:50]}}
    for b in (0, 15, 90):
        ids = [k for k in common if prs[k]["beta_deg"] == b]
        dec[f"tilt_{b}"] = {
            "pairs": len(ids),
            "old_requirement": dict(Counter(passlike(oldp[k]["requirement"]) for k in ids)),
            "a_band_90_at_1rpm": dict(Counter(prs[k]["band90_1rpm"] for k in ids)),
            "b_band_90_at_zero_stop": dict(Counter(prs[k]["band90"] for k in ids)),
            "exact_at_zero_stop": dict(Counter(prs[k]["exact"] for k in ids)),
            "transitions_old_to_a": transitions({k: {"v": passlike(oldp[k]["requirement"])} for k in ids}, "v", prs, "band90_1rpm", ids) if ids else {},
            "transitions_a_to_b": transitions(prs, "band90_1rpm", prs, "band90", ids),
            "by_law": {pol: {"old_pass": sum(passlike(oldp[k]["requirement"]) == "PASS" for k in ids if k.startswith(pol + "|")),
                             "a_pass": sum(prs[k]["band90_1rpm"] == "PASS" for k in ids if k.startswith(pol + "|")),
                             "b_pass": sum(prs[k]["band90"] == "PASS" for k in ids if k.startswith(pol + "|"))}
                       for pol in sorted({k.split("|")[0] for k in ids})}}
    report["decomposition"] = dec


def control_change(report, matched, screen):
    """(c): the same case under another law, the new requirement throughout."""
    out = {}
    if matched:
        mp = pairs(matched)
        for tau in (0.05, 0.075, 0.1, 0.125, 0.2, 0.3, 0.5, 1.0):
            a, b = f"linear {tau:g} s, cuts braked", f"linear {tau:g} s, stop only"
            ids = sorted({p["case_key"] for p in mp.values() if p["policy"] == a} & {p["case_key"] for p in mp.values() if p["policy"] == b})
            fa = {ck: mp[f"{a}|{ck}"] for ck in ids}
            fb = {ck: mp[f"{b}|{ck}"] for ck in ids}
            for beta in (0, 15, 90):
                cks = [ck for ck in ids if fa[ck]["beta_deg"] == beta]
                tr = defaultdict(list)
                for ck in cks:
                    if fa[ck]["band90"] != fb[ck]["band90"]:
                        tr[f"{fa[ck]['band90']} -> {fb[ck]['band90']}"].append(ck)
                out[f"tau {tau:g}: cuts braked -> stop only / tilt {beta}"] = {
                    "pairs": len(cks), "pass_before": sum(fa[ck]["band90"] == "PASS" for ck in cks), "pass_after": sum(fb[ck]["band90"] == "PASS" for ck in cks),
                    "transitions": {k: {"count": len(v), "case_keys": sorted(v)} for k, v in tr.items()}}
    if matched and screen:
        mp, sp = pairs(matched), pairs(screen)
        base = "linear 0.05 s, cuts braked"                                # the earlier main set's strongest law
        shared = sorted({p["case_key"] for p in sp.values()} & {p["case_key"] for p in mp.values() if p["policy"] == base})
        for pol in sorted({p["policy"] for p in sp.values()}):
            cks = [ck for ck in shared if f"{pol}|{ck}" in sp]
            tr = defaultdict(list)
            for ck in cks:
                x, y = mp[f"{base}|{ck}"]["band90"], sp[f"{pol}|{ck}"]["band90"]
                if x != y:
                    tr[f"{x} -> {y}"].append(ck)
            out[f"{base} -> {pol} (screen cases shared with the matched grid)"] = {
                "pairs": len(cks), "transitions": {k: {"count": len(v), "case_keys": sorted(v)} for k, v in tr.items()}}
    report["control_change"] = out


def rank_screen(screen):
    sp = pairs(screen)
    drive = {}                                       # no fallback: a missing input stops the ranking (the structural screen fails closed)
    I = f13.i_nominal()
    qa0 = m13.load_inputs()["aero"]["loads"]["nominal"]["rotor"]["torque_nm"]
    for pol, (law, _cut) in f13.policies("screen").items():
        ts, ws, t_end, d = s13.decel_law(3000.0 * s13.RPM, 0.0, I, qa0, s13.DRIVE["q_bearing"], law, 0.0)
        grid = np.union1d(np.linspace(0.0, t_end, 4001), ts)
        wg = np.interp(grid, ts, ws)
        acc = max((s13.brake_torque(law, w, t) + qa0 * (w / (3000.0 * s13.RPM)) ** 2 + s13.DRIVE["q_bearing"]) / I for w, t in zip(wg, grid))
        acc = max(acc, (d["brake_torque_peak_nm"] + qa0 + s13.DRIVE["q_bearing"]) / I)    # bound: the peak torque at the top speed
        drive[pol] = {"stop_s": t_end, "peak_deceleration_rad_s2": acc, **{k: v for k, v in d.items() if isinstance(v, (int, float))}}
    rows = {}
    for pol in sorted({p["policy"] for p in sp.values()}):
        ps = [p for p in sp.values() if p["policy"] == pol]
        by = {b: Counter(p["band90"] for p in ps if p["beta_deg"] == b) for b in sorted({p["beta_deg"] for p in ps})}
        lv = {L: sum(p[f"band{L}"] == "PASS" for p in ps) for L in LEVELS}
        cls = Counter(c for p in ps for c in p["classes"])
        per_friction = {lvl: sum(p["band90"] == "PASS" for p in ps if p["level"] == lvl and p["beta_deg"] == 15) for lvl in ("low", "mid", "high")}
        pk = drive[pol]
        rows[pol] = {"pairs": len(ps), "band90_by_tilt": {str(b): dict(c) for b, c in by.items()}, "pass_by_level_all_tilts": lv,
                     "exact_pass": sum(p["exact"] == "PASS" for p in ps), "failure_classes": dict(cls), "pass_at_15_by_friction": per_friction,
                     "worst_least_angle_at_15_deg": min((p["least_angle_deg"] for p in ps if p["beta_deg"] == 15 and p["least_angle_deg"] is not None), default=None),
                     "drive": pk,
                     "score": (by.get(15, Counter())["PASS"], sum(by.get(b, Counter())["PASS"] for b in (5, 10, 15, 20)), -sum(c["FAIL"] for c in by.values()),
                               -(pk.get("brake_torque_peak_nm") or 0.0))}
    order = sorted(rows, key=lambda k: rows[k]["score"], reverse=True)
    best_if_known = {lvl: max(rows, key=lambda k: rows[k]["pass_at_15_by_friction"][lvl]) for lvl in ("low", "mid", "high")}
    return rows, order, best_if_known, sp


def structural_alpha_limit():
    """The shaft deceleration at which the root shank's worst utilisation reaches 1 at 3000 rpm: loads13 at the matrix ramp and at the
    linear 0.05 s law's peak, the inertial share being linear in the deceleration (owner-private loads files)."""
    pts = []
    for name in ("loads13.json", "loads13_linear0p05.json"):
        L = json.loads((m13.PRIV / name).read_text(encoding="utf-8"))
        pts.append((L["joint"]["3000"]["alpha_rad_s2"], L["crossings"]["shank_combined_utilisation_xy"]["worst_by_speed"]["3000"]))
    (a0, u0), (a1, u1) = pts
    return {"points_alpha_utilisation": pts, "alpha_at_unit_utilisation_rad_s2": a0 + (1.0 - u0) * (a1 - a0) / (u1 - u0)}


def write_csv(path, prs):
    keys = ["pair_id", "policy", "case_key", "beta_deg", "psi0_deg", "level", "contact", "restitution", "variant", "band90", "band92", "band93", "band94",
            "band90_1rpm", "band92_1rpm", "band93_1rpm", "band94_1rpm", "exact", "old_requirement", "least_angle_deg", "asymmetry_at_stop_deg",
            "angle_at_stop_deg", "angular_speed_at_stop_rad_s", "settle_rel_stop_s", "largest_reopening_deg", "moving_at_dwell_end", "classes", "ids"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for p in sorted(prs.values(), key=lambda p: p["pair_id"]):
            w.writerow([json.dumps(p.get(k)) if isinstance(p.get(k), (list, dict)) else p.get(k) for k in keys])


def public_summary():
    """Counts and statuses only (no geometry-derived number) for the tracked record: functional_summary_20261212.json."""
    rep = json.loads((OUT / "functional_report.json").read_text(encoding="utf-8"))
    fin = json.loads((m13.PRIV / "functional_finalists.json").read_text(encoding="utf-8"))
    dec = rep.get("decomposition") if isinstance(rep.get("decomposition"), dict) else {}
    if not dec:
        raise SystemExit("no complete decomposition in the report: the public summary is not written")
    out = {"schema": "pyfoldable.r13_functional.summary/1", "physical_qualification": False,
           "requirement": "both blades within the 90-95 deg band from the solved shaft's first zero-speed stop through a 2 s dwell; "
                          "deployment, holding and redeployment unchanged; no average of the two blades",
           "reproduced_earlier_main_set": {"pairs": dec.get("pairs_in_both"), "requirement_agrees": dec.get("old_requirement_reproduced", {}).get("agree")},
           "decomposition_pairs_passing": {f"tilt {b}": {"old": dec[f"tilt_{b}"]["old_requirement"].get("PASS", 0),
                                                         "a_band_at_1rpm": dec[f"tilt_{b}"]["a_band_90_at_1rpm"].get("PASS", 0),
                                                         "b_band_at_zero_stop": dec[f"tilt_{b}"]["b_band_90_at_zero_stop"].get("PASS", 0),
                                                         "pairs": dec[f"tilt_{b}"]["pairs"]} for b in (0, 15, 90) if f"tilt_{b}" in dec},
           "control_change_tilt_15": {k: {"pairs": v["pairs"], "pass_before": v["pass_before"], "pass_after": v["pass_after"],
                                          "transitions": {t: x["count"] for t, x in v["transitions"].items()}}
                                      for k, v in rep.get("control_change", {}).items() if "tilt 15" in k and v.get("pass_before") is not None},
           "finalists": fin["finalists"], "excluded_structurally": fin["excluded_structurally"], "ranking_rule": fin["rule"],
           "sets": {}}
    if "optimization_15deg" in rep:
        out["optimization_15deg_band90_pairs"] = rep["optimization_15deg"]
    for name in ("matched", "matched_old", "screen", "final", "holdout", "stress", "refine", "optimize"):
        if name in rep:
            out["sets"][name] = {k: v for k, v in rep[name].items() if k in ("runs", "runs_expected", "complete", "pairs", "refined_pairs", "solver")}
            out["sets"][name]["band90_pairs_by_policy_and_tilt"] = {pol: v["90"] for pol, v in rep[name].items() if isinstance(v, dict) and "90" in v}
    if "refinement" in rep:
        out["refinement"] = {"pairs_refined": rep["refinement"]["pairs_refined"], "band90_verdicts_changed": len(rep["refinement"]["band90_changed"])}
    dst = Path(__file__).resolve().parents[1] / "functional_summary_20261212.json"
    dst.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print("written", dst)


def main(argv):
    what = argv[0] if argv else "report"
    if what == "public":
        public_summary()
        return
    OUT.mkdir(exist_ok=True)
    screen = load("functional_screen.jsonl")
    if what == "screen":
        if screen is None or len(screen) != expected_runs("screen"):
            raise SystemExit(f"the screen is not complete ({0 if screen is None else len(screen)} of {expected_runs('screen')} runs): no finalists")
        rows, order, best_if_known, sp = rank_screen(screen)
        limit = structural_alpha_limit()
        feasible = [k for k in order if rows[k]["drive"]["peak_deceleration_rad_s2"] <= limit["alpha_at_unit_utilisation_rad_s2"]]
        fin = {"finalists": feasible[:2], "chosen_on": "functional_screen.jsonl (tilts 0-20, 6 phases, 9 friction states, restitution 0 / 0.1)",
               "rule": "structurally admissible first (peak deceleration at or below the one at which the root shank's worst row reaches 1 "
                       "at 3000 rpm, loads13 at the ramp and at the linear 0.05 s peak, linear in the deceleration); then most pairs passing the "
                       "90-95 band at 15 deg; then over 5-20 deg; then fewer failures; then the lower peak brake torque",
               "structural_limit": limit, "excluded_structurally": [k for k in order if k not in feasible],
               "ranking": order, "scores": {k: rows[k]["score"] for k in order}, "best_if_the_friction_level_were_known_at_15_deg": best_if_known}
        (m13.PRIV / "functional_finalists.json").write_text(json.dumps(fin, indent=1) + "\n", encoding="utf-8")
        (OUT / "screen_ranking.json").write_text(json.dumps(rows, indent=1, default=float) + "\n", encoding="utf-8")
        write_csv(OUT / "pairs_screen.csv", sp)
        for k in order:
            r = rows[k]
            print(f"{k}: 15deg {r['band90_by_tilt'].get('15')}, levels {r['pass_by_level_all_tilts']}, exact {r['exact_pass']}, "
                  f"by friction@15 {r['pass_at_15_by_friction']}, worst angle@15 {r['worst_least_angle_at_15_deg']}")
        print("finalists:", fin["finalists"], "excluded structurally:", fin["excluded_structurally"], "best if friction known:", best_if_known)
        return
    report = {"schema": "pyfoldable.r13_functional.report/1", "physical_qualification": False}
    complete = {}
    for name in ("matched", "matched_old", "screen", "final", "holdout", "stress", "refine", "optimize"):
        rows = load(f"functional_{name}.jsonl")
        exp = expected_runs(name) if rows is not None else None
        complete[name] = rows is not None and exp is not None and len(rows) == exp
    decomposition(report) if complete["matched_old"] else report.update(decomposition="functional_matched_old.jsonl incomplete or not run")
    matched = load("functional_matched.jsonl") if complete["matched"] else None
    control_change(report, matched, screen if complete["screen"] else None)
    for name in ("matched", "matched_old", "screen", "final", "holdout", "stress", "refine", "optimize"):
        rows = load(f"functional_{name}.jsonl")
        if rows is None:
            continue
        expected = expected_runs(name)
        prs = pairs(rows, strict=complete[name])
        refined = 0
        if name == "final":                                              # the refined verdicts replace the borderline pairs
            prs, refined = with_refined(prs, rows)
        write_csv(OUT / f"pairs_{name}.csv", prs)
        summ = {"runs": len(rows), "runs_expected": expected, "complete": complete[name], "pairs": len(prs), "refined_pairs": refined,
                "solver": dict(Counter(r.get("solver_status") for r in rows))}
        for pol in sorted({p["policy"] for p in prs.values()}):
            ps = {k: p for k, p in prs.items() if p["policy"] == pol}
            summ[pol] = {L: counts(ps, f"band{L}") for L in LEVELS} | {"exact": counts(ps, "exact"), "classes": dict(Counter(c for p in ps.values() for c in p["classes"]))}
        report[name] = summ
    opt_rows, fin_rows = load("functional_optimize.jsonl"), load("functional_final.jsonl")
    if opt_rows and fin_rows and complete["optimize"] and complete["final"]:
        op, fp = pairs(opt_rows, strict=False), pairs(fin_rows, strict=False)
        keys = {p["case_key"] for p in op.values()}
        table = {}
        for pol in sorted({p["policy"] for p in op.values()}):
            ps = [p for p in op.values() if p["policy"] == pol]
            table[pol] = {"pairs": len(ps), "band90_pass": sum(p["band90"] == "PASS" for p in ps), "unresolved": sum(p["band90"] == "UNRESOLVED" for p in ps)}
        for pol in sorted({p["policy"] for p in fp.values()}):
            ps = [p for p in fp.values() if p["policy"] == pol and p["case_key"] in keys]
            table[f"{pol} (final grid, same cases and settings, unrefined)"] = {"pairs": len(ps), "band90_pass": sum(p["band90"] == "PASS" for p in ps),
                                                       "unresolved": sum(p["band90"] == "UNRESOLVED" for p in ps)}
        report["optimization_15deg"] = table
    ref_rows = load("functional_refine.jsonl")
    if fin_rows and ref_rows and complete["refine"] and complete["final"]:
        fp, rp = pairs(fin_rows, strict=False), pairs(ref_rows, strict=False)
        changed = {pid: [fp[pid]["band90"], rp[pid]["band90"]] for pid in rp if pid in fp and fp[pid]["band90"] != rp[pid]["band90"]}
        angle = [abs((rp[pid]["least_angle_deg"] or 0.0) - (fp[pid]["least_angle_deg"] or 0.0)) for pid in rp if pid in fp]
        mids = {pid: p for pid, p in rp.items() if pid not in fp}
        pattern = Counter()
        for pid, p in mids.items():
            pol, key = pid.split("|", 1)
            psi = p["psi0_deg"]
            nb = [fp.get(f"{pol}|{key.replace(f'psi{psi:g}', f'psi{psi + d:g}')}", {}).get("band90") for d in (-2.5, 2.5)]
            pattern["equals a neighbour" if p["band90"] in nb else "differs from both neighbours"] += 1
        report["phase_midpoints"] = {"pairs": len(mids), "pattern": dict(pattern), "resolution_after_midpoints_deg": 2.5 if mids else 5.0}
        report["refinement"] = {"pairs_refined": len(rp) - len(mids), "settings": f13.REFINE, "band90_changed": changed,
                                "least_angle_change_deg_max": max(angle) if angle else None,
                                "rule": "a final-grid pair is refined when a blade's band verdict is UNRESOLVED, its least dwell angle lies within "
                                        "1 deg of 90 deg, or its zero-stop and 1 rpm verdicts differ"}
    (OUT / "functional_report.json").write_text(json.dumps(report, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps({k: (v if k != "control_change" else {kk: {"pairs": vv["pairs"], "pass_before": vv.get("pass_before"), "pass_after": vv.get("pass_after")}
                                                         for kk, vv in v.items() if "tilt 15" in kk})
                      for k, v in report.items() if k in ("old_reference_table", "control_change")}, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main(sys.argv[1:])
