"""Case ledger of the spring-free fold-cycle runs, per blade and per rotor (both blades), with a separate denominator for
each stage of the requirement:

    deployment            deployed by the lowest useful speed                      of resolved runs
    operational holding   seated throughout the useful interval (no unseat event)  of resolved runs
    reaching the stop     any folded-stop contact after the stop command; and no later than the motor stop   of runs that held
    settling              settled folded before / after / within the tolerance of the stop, or not   of runs that held
                          (a refined closure counts by the sign of its converged lateness)
    retention at rest     still seated folded at the end of the dwell                 of runs that reached the folded stop
    under perturbation    static margin >= 0 with the rotor turned, tilted 5 or 15 deg  of settled runs
    redeployment          seated open again after the restart passes the lowest useful speed   of runs with a restart

UNRESOLVED runs (energy check failed, integration failed, or a closure time within the event tolerance of the stop) are
listed by ID and kept out of every pass and fail count. Proportions of a declared parameter matrix are not reliability.
Diagnostic only (declared with the metrics before the runs, not the requirement): within 5 deg of the folded stop before
the motor stop and staying there to the end of the dwell, with deployment, holding and redeployment met.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/ledger13.py [jsonl names ...]
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402

PASS = "PASS_SIMULATION_WITHIN_STATED_ENVELOPE"
MARGINS = ("retention_margin_nm", "retention_margin_any_phase_nm", "retention_margin_tilt5_nm", "retention_margin_tilt15_nm")


def _deployed(r):
    reason = r.get("failure_reason") or ""
    return r.get("deployed_s") is not None and "deployed late" not in reason and "never deployed" not in reason


CONVERGED_S = 1e-5          # a refined closure time counts as converged when its spread over the refinements is below this


def apply_refinement(rows, refinement):
    """Resolve bracketed closures (UNRESOLVED: settled within the event tolerance of the stop) whose closure time converged
    under the tolerance refinement (``outputs/review/r13d/refine_brackets.py``: rtol, atol and step scaled down to 0.1): the
    sign of the converged lateness decides (late fails). Others stay UNRESOLVED. The value as run is kept."""
    by = {}
    for x in refinement or ():
        by.setdefault(x["id"], []).append(x)
    for r in rows:
        runs = sorted(by.get(r["id"], ()), key=lambda x: -x.get("step_scale", 1.0))          # coarse to fine
        if r["requirement"] != "UNRESOLVED" or not runs or "event tolerance of the motor stop" not in (r.get("failure_reason") or ""):
            continue
        if any(x.get("closure_lateness_s") is None or x.get("rest_state") != "seated_folded" for x in runs):
            continue                               # a refined run that is no longer seated folded decides nothing
        v = [x["closure_lateness_s"] for x in runs]
        spread, late = max(v) - min(v), v[-1]
        if spread > CONVERGED_S or abs(late) <= 2.0 * spread + 1e-6:
            continue
        r["requirement_as_run"], r["refined_closure_lateness_s"], r["refinement_spread_s"] = r["requirement"], late, spread
        if late > 0:
            r["requirement"] = "FAIL"
            r["failure_reason"] = f"closed {late * 1e3:.2f} ms after the motor stopped (closure time converged to {spread * 1e6:.2f} us under refinement)"
        else:
            r["requirement"], r["failure_reason"] = PASS, None
        r["mechanism"] = c13.mechanism(r) if "rest_state" in r else r.get("mechanism")
    return rows


def band_ok(r):
    """The 5-degree diagnostic for one blade run (see the module text)."""
    tol = m13.TOL["event_time_s"]
    late = r.get("within_5deg_lateness_s")
    return bool(r["requirement"] != "UNRESOLVED" and _deployed(r) and r.get("held_through_useful") and r.get("held_after_restart") is not False
                and late is not None and late < -tol)


def ledger(rows):
    tol = m13.TOL["event_time_s"]
    unresolved = [r for r in rows if r["requirement"] == "UNRESOLVED"]
    res = [r for r in rows if r["requirement"] != "UNRESOLVED"]
    held = [r for r in res if r.get("held_through_useful")]
    reached = [r for r in held if (r.get("folded_contacts_after_shutdown") or 0) > 0]
    settled = [r for r in held if r.get("settled_closure_s") is not None]

    def side(r):                                       # a refined closure counts by the sign of its converged lateness
        x = r.get("refined_closure_lateness_s", r.get("closure_lateness_s"))
        if x is None:
            return None
        if "refined_closure_lateness_s" in r:
            return "before" if x < 0 else "after"
        return "before" if x < -tol else "after" if x > tol else "bracket"
    sides = [side(r) for r in settled]
    out = {"runs": len(rows), "unresolved": {"count": len(unresolved), "ids": [r["id"] for r in unresolved]}, "resolved": len(res),
           "deployment": {"count": sum(1 for r in res if _deployed(r)), "of": len(res)},
           "operational_holding": {"count": len(held), "of": len(res)},
           "brief_unseat_events_in_useful": sum(int(r.get("unseated_in_useful") or 0) for r in res),
           "reached_folded_stop": {"count": len(reached), "of": len(held)},
           "reached_folded_before_stop": {"count": sum(1 for r in held if r.get("reached_folded_before_stop")), "of": len(held)},
           "settled_folded": {"before_stop": sides.count("before"), "after_stop": sides.count("after"), "bracketing_stop": sides.count("bracket"),
                              "not_settled": len(held) - len(settled), "of": len(held)},
           "retained_at_rest": {"count": sum(1 for r in reached if r.get("rest_state") == "seated_folded"), "of": len(reached)},
           "diagnostic_within_5deg_before_stop": {"count": sum(1 for r in held if band_ok(r)), "of": len(held)}}
    for key in MARGINS[1:]:
        have = [r[key] for r in settled if r.get(key) is not None]
        out[f"retained_{key.replace('retention_margin_', '').replace('_nm', '')}"] = {"count": sum(1 for x in have if x >= 0.0), "of": len(have)}
    restart = [r for r in res if r.get("held_after_restart") is not None]
    out["redeployed_on_restart"] = {"count": sum(1 for r in restart if r["held_after_restart"]), "of": len(restart)}
    out["full_requirement"] = {"pass": sum(1 for r in res if r["requirement"] == PASS), "fail": sum(1 for r in res if r["requirement"] == "FAIL"),
                               "of": len(res)}
    out["mechanisms"] = dict(Counter(r["mechanism"] for r in res if r["requirement"] == "FAIL"))
    return out


def pairs(rows):
    """Rotor results: a pair fails if either blade fails, is UNRESOLVED if either is (and none fails), passes only when both
    pass. A run with blade "both" (vertical shaft, equal blades: identical by symmetry) stands for the pair."""
    groups = {}
    for r in rows:
        groups.setdefault(r["pair_id"], {})[r["blade"]] = r
    out = []
    for pid, g in groups.items():
        if "both" in g:
            members = [g["both"]]
        elif {"1", "2"} <= set(g):
            members = [g["1"], g["2"]]
        else:
            raise ValueError(f"pair {pid} needs blade 1 and blade 2 or one symmetric run (blade 'both'); it has {sorted(g)}")
        reqs = [m["requirement"] for m in members]
        req = "FAIL" if "FAIL" in reqs else "UNRESOLVED" if "UNRESOLVED" in reqs else PASS
        first = members[0]
        keep = {k: first.get(k) for k in ("group", "beta_deg", "level", "contact", "restitution", "tau_b", "variant", "aero", "I_motor",
                                          "q_bearing", "n_min", "psi0_deg") if k in first}
        lat = [m.get("closure_lateness_s") for m in members]
        band = "UNRESOLVED" if any(m["requirement"] == "UNRESOLVED" for m in members) else "YES" if all(band_ok(m) for m in members) else "NO"
        out.append({"pair_id": pid, "requirement": req, "diagnostic_both_within_5deg_before_stop": band, **keep, "ids": [m["id"] for m in members],
                    "mechanisms": [m.get("mechanism") for m in members],
                    "latest_closure_lateness_s": max(lat) if all(x is not None for x in lat) else None,
                    "worst_retention_margin_nm": min((m.get("retention_margin_nm") for m in members if m.get("retention_margin_nm") is not None), default=None)})
    return out


def functional_pairs(rows):
    """Rotor results under the functional requirement: a pair fails if either blade fails, is UNRESOLVED if either is (and
    none fails), and passes only when both blades pass; never an average of the two angles. The least angle of the pair, the
    angle difference at the stop, and each failing blade's class are reported."""
    groups = {}
    for r in rows:
        groups.setdefault(r["pair_id"], {})[r["blade"]] = r
    out = []
    for pid, g in groups.items():
        members = [g["both"]] if "both" in g else [g[k] for k in ("1", "2") if k in g]
        if "both" not in g and len(members) != 2:
            raise ValueError(f"pair {pid} needs blade 1 and blade 2 or one symmetric run")
        verdicts = [m.get("functional") for m in members]
        req = "FAIL" if "FAIL" in verdicts else "UNRESOLVED" if any(v != "PASS" for v in verdicts) else "PASS"
        angles = [m.get("least_angle_in_dwell_deg") for m in members]
        stops = [m.get("angle_at_zero_stop_deg") for m in members]
        first = members[0]
        keep = {k: first.get(k) for k in ("group", "policy", "case_key", "beta_deg", "level", "contact", "restitution", "restitution_folded", "tau_b",
                                          "law", "cut", "variant", "psi0_deg", "mu", "mu_label") if k in first}
        out.append({"pair_id": pid, "functional": req, **keep, "ids": [m["id"] for m in members],
                    "least_angle_deg": min(a for a in angles if a is not None) if any(a is not None for a in angles) else None,
                    "asymmetry_at_stop_deg": (abs(stops[0] - stops[1]) if len(stops) == 2 and None not in stops else 0.0 if len(stops) == 1 else None),
                    "classes": [m.get("functional_class") for m in members if m.get("functional") != "PASS"],
                    "exact": "PASS" if all(m.get("f_exact_zero") == "PASS" for m in members) else "FAIL"})
    return out


def load(name):
    """The rows of one set with one classification rule for every set (whenever its rows were written) and the converged
    refinements of bracketed closures applied."""
    rows = [json.loads(x) for x in (m13.PRIV / name).read_text(encoding="utf-8").splitlines() if x.strip()]
    for r in rows:
        if r.get("solver_status") == "resolved" and "rest_state" in r:
            r["mechanism"] = c13.mechanism(r)
    ref = m13.PRIV / "bracket_refinement.json"
    return apply_refinement(rows, json.loads(ref.read_text(encoding="utf-8")) if ref.exists() else None)


def main(argv):
    names = argv or ["cycle_baseline.jsonl", "stops_main.jsonl", "stops_sens.jsonl", "stops_unequal.jsonl", "stops_folded.jsonl",
                     "stops_partial.jsonl", "stops_boundary.jsonl", "stops_brakestop.jsonl"]
    report = {"schema": "pyfoldable.r13_autofold.ledger/1", "physical_qualification": False}
    for name in names:
        path = m13.PRIV / name
        if not path.exists():
            continue
        rows = load(name)
        entry = {"per_blade": ledger(rows)}
        if all("pair_id" in r for r in rows):
            pr = pairs(rows)
            entry["per_rotor"] = {"pairs": len(pr), "pass": sum(1 for p in pr if p["requirement"] == PASS),
                                  "fail": sum(1 for p in pr if p["requirement"] == "FAIL"),
                                  "unresolved": sum(1 for p in pr if p["requirement"] == "UNRESOLVED"),
                                  "diagnostic_both_within_5deg_before_stop": sum(1 for p in pr if p["diagnostic_both_within_5deg_before_stop"] == "YES")}
            (m13.PRIV / name.replace(".jsonl", "_pairs.json")).write_text(json.dumps(pr, indent=1, default=float) + "\n", encoding="utf-8")
        report[name] = entry
        print(name, json.dumps(entry, default=float)[:1500])
    (m13.PRIV / "ledger13.json").write_text(json.dumps(report, indent=1, default=float) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
