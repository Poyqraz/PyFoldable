"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

A fine sweep of the linear stop's duration for the states whose closure is not monotonic in it (owner-private output):
with the shaft horizontal the rotor phase at which the blade folds decides whether gravity helps or hinders, so the
bisection's boundary can pass, fail and pass again. For each state the sweep gives the shortest duration from which every
longer one in the sweep closes in time (the robust boundary) beside the shortest that closes at all.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/sweep13.py <spring> [--workers N]
        [--contacts faces,centred] [--e 0.3,0.6] [--from 0.5] [--to 4.0] [--tag name]
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boundary13 as b13  # noqa: E402
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402


def durations(t0=0.5, t1=4.0):
    return tuple(np.round(np.arange(t0, t1 + 1e-9, 0.05), 3))


def one(job):
    state, t = job
    row = c13.run_one({**state, "shutdown": ("linear", float(t)), "id": f"s:{t:.3f}"})
    return {"t_s": float(t), "closes": b13.closes(row), "lateness_s": row.get("closure_lateness_s"), "status": row["requirement"]}


def main(argv):
    spring = argv[0]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d                      # noqa: E731
    workers = int(opt("--workers", 8))
    contacts = opt("--contacts", "faces").split(",")
    es = [float(x) for x in opt("--e", "0.3,0.6").split(",")]
    DURATIONS = durations(float(opt("--from", 0.5)), float(opt("--to", 4.0)))
    tag = opt("--tag", "")
    states = []
    for contact in contacts:
        for e in es:
            for psi in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
                states.append({"group": "sweep", "up_s": 1.0, "level": "low", "contact": contact, "orientation": "horizontal", "psi0": psi,
                               "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring, "theta0_deg": 95.0})
    jobs = [(s, t) for s in states for t in DURATIONS]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(one, jobs, chunksize=4))
    out = []
    for i, s in enumerate(states):
        runs = res[i * len(DURATIONS):(i + 1) * len(DURATIONS)]
        first = next((r["t_s"] for r in runs if r["closes"]), None)
        robust = None
        for k in range(len(runs)):
            if all(r["closes"] for r in runs[k:]):
                robust = runs[k]["t_s"]
                break
        out.append({**s, "shortest_closing_s": first, "robust_from_s": robust, "runs": runs,
                    "alternations": sum(1 for a, b in zip(runs, runs[1:]) if a["closes"] != b["closes"])})
    (m13.PRIV / f"sweep_{spring}{tag}.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    for o in out:
        print(f"{o['contact']} e {o['restitution']} phase {math.degrees(o['psi0']):.0f}: first closing {o['shortest_closing_s']} s, every longer from "
              f"{o['robust_from_s']} s, alternations {o['alternations']}")


if __name__ == "__main__":
    main(sys.argv[1:])
