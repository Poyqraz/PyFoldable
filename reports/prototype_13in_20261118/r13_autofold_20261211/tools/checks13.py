"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

Numerical and pairing checks of the selected spring's matrix (owner-private output):

* refinement: a stratified sample of the study's cases rerun with rtol, atol and the largest step halved
  (``skew_hinge_cycle.refinement_check``): the same event sequence, event times within 1 ms and the final angle within 1e-4 rad;
* blade pairs: the two blades of a rotor with unequal mass, friction and spring (tolerance corners), run on the same
  prescribed history (``run_blade_pair``): asynchronous deployment and closure, and the unbalance force they leave.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/checks13.py <spring> [--workers N]
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402


def refine(case):
    inp = m13.load_inputs()
    hist, _ = c13.history(case["up_s"], tuple(case["shutdown"]))
    model = m13.model_of(inp, case["level"], case["contact"], case["orientation"], aero=case["aero"], folded=case["folded"],
                         spring=c13.spring_of(case["spring"]), psi0=case["psi0"], restitution=case["restitution"],
                         friction_scale=case.get("friction_scale", 1.0))
    w_max = max(abs(v) for v in hist.omegas_rad_s)
    step = min(1e-3, 0.9 * (math.pi / 8) / w_max) if case["orientation"] == "horizontal" else 1e-3
    try:
        r = shc.refinement_check(model, hist, math.radians(case["theta0_deg"]), max_step_s=step, output_dt_s=max(step, 1e-3))
    except Exception as exc:
        return {**case, "refinement": {"passed": False, "error": f"{type(exc).__name__}: {exc}"}}
    r.pop("result")
    return {**case, "refinement": r}


def pair(job):
    inp = m13.load_inputs()
    hist, phases = c13.history(1.0, tuple(job["shutdown"]))
    a = m13.model_of(inp, "low", job["contact"], job["orientation"], spring=c13.spring_of(job["spring_a"]), restitution=job["e"])
    b = m13.model_of(inp, "low", job["contact"], job["orientation"], spring=c13.spring_of(job["spring_b"]), restitution=job["e"],
                     mass_scale=job["mass_b"], friction_scale=job["friction_b"], psi0=math.pi)
    w_max = max(abs(v) for v in hist.omegas_rad_s)
    step = min(1e-3, 0.9 * (math.pi / 8) / w_max) if job["orientation"] == "horizontal" else 1e-3
    res = shc.run_blade_pair(a, b, hist, math.radians(95.0), max_step_s=step, output_dt_s=max(step, 1e-3))
    ma, mb = (m13.metrics({**res[k], "_history": hist}, phases) for k in ("a", "b"))
    keys = ("deployed_s", "release_s", "release_rpm", "settled_closure_s", "closure_lateness_s", "final_state")
    return {**job, "a": {k: ma.get(k) for k in keys}, "b": {k: mb.get(k) for k in keys},
            "asymmetry": {k: v for k, v in res["asymmetry"].items() if k != "statement"},
            "both_pass": all(m["deployed_s"] is not None and m.get("held_through_useful") and m.get("settled_closure_s") is not None
                             and (m.get("closure_lateness_s") or 0.0) <= m13.TOL["event_time_s"] for m in (ma, mb))}


def main(argv):
    spring = argv[0]
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 6
    sample = []
    for scale in (1.0, 1.5):
        for sd in [("linear", 0.3), ("linear", 1.0), ("linear", 3.0), ("coast", 0.5), ("restart", 1.0)]:
            for e in (0.0, 0.6):
                for contact, o, psi in (("faces", "vertical_down", 0.0), ("bore_edges", "horizontal", 0.5 * math.pi)):
                    sample.append({"group": "refine", "up_s": 1.0, "shutdown": sd, "level": "low", "friction_scale": scale, "contact": contact,
                                   "orientation": o, "psi0": psi, "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring,
                                   "theta0_deg": 95.0})
    jobs = []
    for sd in (("linear", 1.0), ("linear", 3.0), ("coast", 0.5)):
        for o in ("vertical_down", "horizontal"):
            for e in (0.0, 0.3):
                jobs.append({"shutdown": sd, "orientation": o, "contact": "faces", "e": e, "spring_a": "partA_high", "spring_b": "partA_low",
                             "mass_b": 1.15, "friction_b": 1.5})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        ref = list(pool.map(refine, sample))
        pairs = list(pool.map(pair, jobs))
    out = {"spring": spring, "refinement": ref, "pairs": pairs,
           "refinement_passed": sum(1 for r in ref if r["refinement"].get("passed")), "refinement_runs": len(ref),
           "pairs_both_pass": sum(1 for p in pairs if p["both_pass"])}
    (m13.PRIV / f"checks_{spring}.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    print(spring, "refinement passed", out["refinement_passed"], "of", len(ref), "; pairs both pass", out["pairs_both_pass"], "of", len(pairs),
          "; largest unbalance force", max(p["asymmetry"]["max_unbalance_force_n"] for p in pairs))


if __name__ == "__main__":
    main(sys.argv[1:])
