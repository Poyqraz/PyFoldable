"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

The largest joint friction at which a blade with a named spring still deploys by the lowest useful speed and stays on
the open stop through the useful interval (owner-private output): bisection on the friction scale (static and kinetic
coefficients scaled together from the 'low' level, 0.20 / 0.15) per contact state, orientation and restitution, on the
canonical cycle with a 10 s stop (closure is not judged here: boundary13 does that).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/friction13.py <spring|none> [--workers N]
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402

LO, HI, ITER = 1.0, 3.5, 8                     # friction scale: mu_s from 0.20 to 0.70


def deploys_and_holds(row):
    """Deployed in time and held through the useful interval, in a run that resolved with its energy balance closed."""
    reasons = row.get("failure_reason") or ""
    return (row["solver_status"] == "resolved" and bool(row.get("energy_check_passed")) and "deployed" not in reasons
            and "left the open stop" not in reasons)


def limit(state):
    def run(scale):
        return c13.run_one({**state, "friction_scale": scale, "id": f"f:{scale:.4f}"})
    if not deploys_and_holds(run(LO)):
        return {**state, "mu_s_limit": None, "why": "fails at the lowest friction tried (0.20)"}
    if deploys_and_holds(run(HI)):
        return {**state, "mu_s_limit": f">= {0.2 * HI:.2f}"}
    a, b = LO, HI
    for _ in range(ITER):
        m = 0.5 * (a + b)
        a, b = (m, b) if deploys_and_holds(run(m)) else (a, m)
    return {**state, "mu_s_limit": 0.2 * a, "mu_s_fails_at": 0.2 * b}


def main(argv):
    spring = None if argv[0] == "none" else argv[0]
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 6
    states = []
    for contact in m13.CONTACTS:
        for o, psi in [("vertical_down", 0.0), ("vertical_up", 0.0)] + [("horizontal", p) for p in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi)]:
            for e in (0.0, 0.3, 0.6):
                states.append({"group": "friction", "up_s": 1.0, "shutdown": ("linear", 10.0), "level": "low", "contact": contact, "orientation": o,
                               "psi0": psi, "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring, "theta0_deg": 95.0})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(limit, states))
    out = m13.PRIV / f"friction_{argv[0]}.json"
    out.write_text(json.dumps(rows, indent=1, default=float) + "\n", encoding="utf-8")
    num = [r["mu_s_limit"] for r in rows if isinstance(r["mu_s_limit"], float)]
    print(argv[0], len(rows), "states; lowest limit", min(num) if num else None, "; by contact:",
          {c: min((r["mu_s_limit"] for r in rows if r["contact"] == c and isinstance(r["mu_s_limit"], float)), default=None) for c in m13.CONTACTS})


if __name__ == "__main__":
    main(sys.argv[1:])
