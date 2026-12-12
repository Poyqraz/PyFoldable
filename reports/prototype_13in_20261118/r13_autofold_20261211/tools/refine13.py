"""Refine the runs whose settled closure lies within the event tolerance of the motor stop (owner-private output): every
such row of the matrices is run again with rtol, atol and the largest step scaled by 0.5, 0.25 and 0.1
(``skew_hinge_cycle.refinement_check``'s convention) and its closure lateness recorded each time. ``ledger13.apply_refinement``
resolves a row only when the lateness converged and every refined run is still seated folded.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/refine13.py [--workers N]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402

SCALES = (1.0, 0.5, 0.25, 0.1)
SETS = ("cycle_baseline", "stops_main", "stops_sens", "stops_unequal", "stops_folded", "stops_partial", "stops_boundary", "stops_brakestop")


def bracketed():
    """(set, row id) of every row whose closure time is bracketed by the event tolerance of the stop."""
    out = []
    for name in SETS:
        p = m13.PRIV / f"{name}.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                r = json.loads(line) if line.strip() else None
                if r and r["requirement"] == "UNRESOLVED" and "event tolerance of the motor stop" in (r.get("failure_reason") or ""):
                    out.append((name, r["id"]))
    return out


def one(job):
    name, case, scale = job
    case = {**case, "step_scale": scale}
    r = c13.run_one(case) if name == "cycle_baseline" else s13.run_case(case)
    return {"set": name, "id": case["id"], "step_scale": scale, "requirement": r["requirement"], "closure_lateness_s": r.get("closure_lateness_s"),
            "rest_state": r.get("rest_state"), "energy_relative_residual": r.get("energy_relative_residual"), "max_step_s": r.get("max_step_s")}


def main(argv):
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 8
    targets = bracketed()
    cases = {}
    for name in {n for n, _ in targets}:
        source = c13.cases("baseline") if name == "cycle_baseline" else s13.cases(name[len("stops_"):])
        cases[name] = {c["id"]: c for c in source}
    jobs = [(name, cases[name][i], scale) for scale in SCALES for name, i in targets]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        out = list(pool.map(one, jobs))
    (m13.PRIV / "bracket_refinement.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    by = {}
    for r in out:
        by.setdefault(r["id"], []).append(r)
    for i, rs in by.items():
        print(i, " | ".join(f"x{r['step_scale']:g}: {r['requirement'][:4]} "
                            f"{None if r['closure_lateness_s'] is None else round(r['closure_lateness_s'] * 1e3, 4)} ms" for r in rs))
    print(len(targets), "bracketed rows refined")


if __name__ == "__main__":
    main(sys.argv[1:])
