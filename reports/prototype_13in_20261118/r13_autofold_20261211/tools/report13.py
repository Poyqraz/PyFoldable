"""The record's two outputs from the owner-private results: the public summary (counts, statuses and verdict words; no
geometry-derived number: no moment, margin, mass, lever, angle of the joint or stop time) and the private machine-readable
case rows with their final statuses and mechanisms.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/report13.py

Status vocabulary (the task's): PASS_CAD, PASS_SIMULATION_WITHIN_STATED_ENVELOPE, FAIL, UNRESOLVED, NOT_EVALUATED,
NOT_PHYSICALLY_TESTED, and for the aerodynamic record UNCHANGED MODEL INPUTS. One mechanism rule (``cycle13.mechanism``)
is applied to every set when it is read, with converged refinements of bracketed closures (``ledger13.load``). Inputs: ``ledger13.py``'s ledger and pair files, ``gravity13.json``, the
operator release's manifest and the load file (bands only).
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ledger13  # noqa: E402

REPO = HERE.parents[3]
PRIV = REPO / "outputs/private/r13_autofold_20261211"
PUB = HERE.parent
SPEEDS = ("3000", "4500", "6000")
RELEASE_RAR = Path("/mnt/c/Users/cancor/Documents/PyFoldable_CAD/R13B_OPERATOR_R13.3-OP1_build/R13B_OPERATOR_R13.3-OP1.rar")
SETS = {"cycle_baseline": "prescribed speed histories (scenarios, not a motor), spring-free, 1198 runs as first reported",
        "stops_main": "realisable stops (reduced rotor/motor torque balance), both blades, shaft vertical thrust-up, tilted 15 deg, horizontal",
        "stops_sens": "one drive or speed-band parameter at a time, shaft vertical thrust-up",
        "stops_unequal": "blade 2 differs from blade 1 (mass, friction, start angle, restitution)",
        "stops_folded": "the other two declared air-load laws on a folding blade",
        "stops_partial": "a stop broken off at a low speed, back to the useful speed, then the final stop",
        "stops_boundary": "the thrust-up brake and restitution edges, at the nominal and a halved time step",
        "stops_brakestop": "an ESC that brakes only on the stop command (the throttle cut coasts)"}
PASS = ledger13.PASS


def band(u):
    return "below 0.5" if u < 0.5 else "0.5 to 1" if u < 1.0 else "1 to 2" if u < 2.0 else "2 or more"


def crossing_band(v):
    if v is None:
        return "not reached up to 6000 rpm"
    if isinstance(v, str):
        return v
    return "below 3000 rpm" if v < 3000 else "between 3000 and 4500 rpm" if v <= 4500 else "between 4500 and 6000 rpm"


def rows_of(name):
    return ledger13.load(f"{name}.jsonl") if (PRIV / f"{name}.jsonl").exists() else None


def tau_label(t):
    return "coast" if t is None else f"{t:g} s"


def pair_table(pairs, keys):
    """pass / pairs per key tuple, for the requirement and the 5-degree diagnostic."""
    tab = collections.defaultdict(lambda: [0, 0, 0, 0])
    for p in pairs:
        k = " | ".join(str(tau_label(p.get(x)) if x == "tau_b" else p.get(x)) for x in keys)
        t = tab[k]
        t[0] += p["requirement"] == PASS
        t[1] += 1
        t[2] += p["diagnostic_both_within_5deg_before_stop"] == "YES"
        t[3] += p["requirement"] == "UNRESOLVED"
    return {k: {"pass": v[0], "pairs": v[1], "diagnostic_within_5deg": v[2], "unresolved": v[3]} for k, v in sorted(tab.items())}


def gravity_words():
    p = PRIV / "gravity13.json"
    if not p.exists():
        return None
    g = json.loads(p.read_text(encoding="utf-8"))
    out = {"precheck": "reproduced from the R13.3 package records (the owner's three numbers match to their stated digits); "
                       "tau_g = -dU/dtheta holds; the dynamics module's gravity term equals the formula; clevis.outer_at's positive "
                       "fold is the dynamics' positive fold; the delivered assembly's open/folded centre of mass agrees",
           "moving_body": "the outer blade alone; the pivot stack's items lie on the hinge axis",
           "by_shaft_inclination_from_thrust_up": {}}
    for beta, s in g["by_inclination"].items():
        n = s["azimuths"]
        both = s["azimuths_with_both_retained"]
        out["by_shaft_inclination_from_thrust_up"][f"{beta} deg"] = {
            "gravity_on_the_folded_stop": ("opens it at every rest azimuth (friction-held endpoint)" if s["tau_g_95_range_nmm"][1] < 0
                                           else "folds it at every rest azimuth (gravity-favoured endpoint)" if s["tau_g_95_range_nmm"][0] > 0
                                           else "folds one blade and opens the other at most rest azimuths"),
            "both_folded_blades_retained_at_rest_azimuths": f"{min(both.values())} to {max(both.values())} of {n} (over the nine friction states)",
            "nudged_10_deg_both_return": f"{min(s['nudged_10deg_returns_both'].values())} to {max(s['nudged_10deg_returns_both'].values())} of {n}"}
    return out


def release():
    p = PRIV / "operator_R13.3-OP1/PAKET.json"
    out = {"name": "R13.3-OP1", "archive": "R13B_OPERATOR_R13.3-OP1.rar", "status": "kept: valid, spring-free and unchanged; no new release issued"}
    if RELEASE_RAR.exists():
        b = RELEASE_RAR.read_bytes()
        out.update(sha256=hashlib.sha256(b).hexdigest(), bytes=len(b))
    if p.exists():
        out["paket_json_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        out["package_sha256_in_paket_json"] = json.loads(p.read_text(encoding="utf-8")).get("package_sha256")
    return out


def main():
    inputs_sha = hashlib.sha256((PRIV / "dynamics_inputs.json").read_bytes()).hexdigest()
    pub = {"schema": "pyfoldable.r13_autofold.summary/3", "physical_qualification": False,
           "status_vocabulary": ["PASS_CAD", "PASS_SIMULATION_WITHIN_STATED_ENVELOPE", "FAIL", "UNRESOLVED", "NOT_EVALUATED",
                                 "NOT_PHYSICALLY_TESTED", "UNCHANGED MODEL INPUTS"],
           "inputs_sha256": inputs_sha,
           "selected_design": {"name": "R13.3 (R13B)", "return_element": "none", "geometry_and_hardware": "unchanged from 18de26a"},
           "withdrawn_alternative": {"name": "R13.4-S", "what": "a torsion return spring with a longer pivot stack and two drilled holes",
                                     "status": "WITHDRAWN by the owner's no-spring constraint; never issued; its evidence is kept private as history"},
           "operator_release": release(),
           "thrust": {"label": "UNCHANGED MODEL INPUTS", "why": "no deployed geometry, pose, hardware or surface condition changed",
                      "evidence_level": "still-air blade-element momentum estimate with bounded section coefficients (no polars for this "
                                        "section); R13.3 profile continuity PARTIAL; no 3D flow solution of the joint; no measurement"},
           "gravity": gravity_words(), "ledgers": {}, "pairs": {}}
    case_rows = []
    for name, what in SETS.items():
        rows = rows_of(name)
        if rows is None:
            continue
        L = ledger13.ledger(rows)
        entry = {"what": what, "per_blade": L}
        if all("pair_id" in r for r in rows):
            pr = ledger13.pairs(rows)
            entry["per_rotor"] = {"pairs": len(pr), "pass": sum(p["requirement"] == PASS for p in pr),
                                  "fail": sum(p["requirement"] == "FAIL" for p in pr), "unresolved": sum(p["requirement"] == "UNRESOLVED" for p in pr),
                                  "diagnostic_within_5deg": sum(p["diagnostic_both_within_5deg_before_stop"] == "YES" for p in pr)}
            keys = {"stops_main": ("beta_deg", "restitution", "tau_b"), "stops_sens": ("variant", "restitution", "tau_b"),
                    "stops_unequal": ("variant", "beta_deg", "tau_b"), "stops_folded": ("variant", "restitution", "tau_b"),
                    "stops_partial": ("variant", "restitution", "tau_b"), "stops_boundary": ("variant", "restitution", "tau_b"),
                    "stops_brakestop": ("restitution", "tau_b")}[name]
            pub["pairs"][name] = pair_table(pr, keys)
        pub["ledgers"][name] = entry
        for r in rows:
            case_rows.append({"set": name, **{k: r.get(k) for k in (
                "id", "pair_id", "blade", "group", "variant", "beta_deg", "psi0_deg", "level", "contact", "restitution", "tau_b", "cut_coast",
                "interrupt_rpm", "step_scale", "aero", "folded", "I_motor", "q_bearing", "n_min", "mass_scale", "friction_scale", "theta0_deg",
                "up_s", "shutdown", "orientation", "psi0", "solver_status", "energy_relative_residual", "energy_check_passed", "requirement",
                "failure_reason", "mechanism", "deployed_s", "held_through_useful", "unseated_in_useful", "holding_margin_min_nm",
                "held_after_restart", "release_rpm", "first_folded_contact_s", "reached_folded_before_stop", "motor_stop_s", "settled_closure_s",
                "closure_lateness_s", "within_5deg_lateness_s", "rest_state", "rest_angle_deg", "rest_gravity_nm", "rest_capacity_nm",
                "retention_margin_nm", "retention_margin_any_phase_nm", "retention_margin_tilt5_nm", "retention_margin_tilt15_nm",
                "folded_contacts_after_shutdown", "rebounds_after_shutdown", "stop_s", "reduction_s", "requirement_as_run",
                "refined_closure_lateness_s", "refinement_spread_s")}, "inputs_sha256": inputs_sha})
    with (PRIV / "case_rows_final.jsonl").open("w", encoding="utf-8") as f:
        for r in case_rows:
            f.write(json.dumps(r, default=float) + "\n")
    p = PRIV / "loads13.json"
    if p.exists():
        L = json.loads(p.read_text(encoding="utf-8"))
        jt, rt = {}, {}
        for rpm in SPEEDS:
            v = L["joint"][rpm]
            worst = {}
            for c in v["cases"].values():
                for k, u in c["rows"].items():
                    worst[k] = max(worst.get(k, 0.0), u)
            jt[rpm] = {"centrifugal_only": {k: band(u) for k, u in v["centrifugal_only"]["rows"].items()}, "all_loads_worst": {k: band(u) for k, u in worst.items()},
                       "cheeks_with_hardware_worst": {lab: {k: band(x) for k, x in d.items() if k in ("bearing_cheeks", "net_cheeks", "cheek_root_upper_bound")}
                                                      for lab, d in v["cheeks_with_hardware_at_the_worst_aero_case"].items()}}
            v = L["root"][rpm]
            worst = {}
            for c in v["cases"].values():
                for k, u in c["rows"].items():
                    if "utilisation" in k:
                        worst[k] = max(worst.get(k, 0.0), u)
            rt[rpm] = {"centrifugal_only": {k: band(u) for k, u in v["centrifugal_only_rows"].items() if "utilisation" in k},
                       "all_loads_worst": {k: band(u) for k, u in worst.items()}}
        pub["loads"] = {"return_element": "none (spring-free cases only)", "joint_rows": jt, "root_rows": rt,
                        "root_shank_in_layers_reaches_1": crossing_band(L["crossings"]["shank_combined_utilisation_xy"]["reaches_1_near_rpm"]),
                        "root_bore_bearing_reaches_1": crossing_band(L["crossings"]["bore_bearing_peak_utilisation"]["reaches_1_near_rpm"]),
                        "clamp_preload_exceeds_the_printed_floors": "between 4500 and 6000 rpm" if L["clamp"]["conflict_from_rpm"] == 6000.0
                        else crossing_band(L["clamp"]["conflict_from_rpm"])}
    (PUB / "summary_R13_autofold.json").write_text(json.dumps(pub, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    for k, v in pub["ledgers"].items():
        print(k, json.dumps(v.get("per_rotor"), default=float), json.dumps(v["per_blade"]["full_requirement"]))
    print(len(case_rows), "case rows ->", PRIV / "case_rows_final.jsonl")


if __name__ == "__main__":
    main()
