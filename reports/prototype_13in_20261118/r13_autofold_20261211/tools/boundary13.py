"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

Shortest linear shutdown (from the useful speed to rest) after which a blade is settled folded by the motor stop, per
declared state, for a named spring (owner-private output). Bisection on the shutdown duration of the canonical cycle
(cycle13.history); a state whose run fails before shutdown (not deployed, or released during useful operation) has no
boundary and says why. Closure lateness is not assumed monotonic in the duration: the bisection's bracket is checked at
both ends and the found boundary is re-run 10 % shorter and longer (``sweep13`` maps the states where it is not). A run
whose energy check fails counts as not closing and is listed (UNRESOLVED runs are not evidence either way).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/boundary13.py <spring> [--workers N]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402

T_LO, T_HI, ITER = 0.05, 20.0, 9


def resolved(row):
    """A run counts in a bracket only when it resolved and its energy balance closed (otherwise UNRESOLVED: not evidence)."""
    return row["solver_status"] == "resolved" and bool(row.get("energy_check_passed"))


def closes(row):
    return resolved(row) and row.get("settled_closure_s") is not None and \
        row["closure_lateness_s"] is not None and row["closure_lateness_s"] <= m13.TOL["event_time_s"]


def before_shutdown_ok(row):
    reasons = row.get("failure_reason") or ""
    return resolved(row) and "deployed" not in reasons and "left the open stop" not in reasons


def boundary(state):
    unresolved = []

    def run(t):
        row = c13.run_one({**state, "shutdown": ("linear", t), "id": f"b:{t:.4f}"})
        if not resolved(row):
            unresolved.append(round(t, 4))
        return row
    hi = run(T_HI)
    if not before_shutdown_ok(hi):
        return {**state, "boundary_s": None, "why": hi.get("failure_reason") or hi.get("solver_status"), "unresolved_runs_s": unresolved}
    if not closes(hi):
        return {**state, "boundary_s": None, "why": f"does not close by the stop even after {T_HI:g} s: {hi.get('failure_reason')}",
                "unresolved_runs_s": unresolved}
    lo = run(T_LO)
    if closes(lo):
        return {**state, "boundary_s": f"<= {T_LO}", "why": "closes even after the shortest stop tried", "unresolved_runs_s": unresolved}
    a, b = T_LO, T_HI
    for _ in range(ITER):                                     # geometric bisection: the range spans 400:1
        m = (a * b) ** 0.5
        a, b = (a, m) if closes(run(m)) else (m, b)
    check = {"shorter_10pct_closes": closes(run(0.9 * b)), "longer_10pct_closes": closes(run(1.1 * b))}
    r = run(b)
    return {**state, "boundary_s": b, "bracket_s": [a, b], "release_rpm_at_boundary": r.get("release_rpm"),
            "deceleration_rad_s2": c13.N_OP * c13.RPM / b, **check, "unresolved_runs_s": unresolved,
            # from the release to the motor stop at this boundary: the low-speed part of the stop the fold needs
            "release_to_stop_s": (b * r["release_rpm"] / c13.N_OP) if r.get("release_rpm") else None}


def main(argv):
    spring = argv[0]
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 6
    states = []
    for level, scale in (("low", 1.0), ("low", 1.5), ("mid", 1.0)):         # static friction 0.20, 0.30 and 0.40
        for contact in m13.CONTACTS:
            for orient, psi in (("vertical_down", 0.0), ("vertical_up", 0.0), ("horizontal", 0.0), ("horizontal", 3.14159)):
                for e in (0.0, 0.3, 0.6):
                    states.append({"group": "boundary", "up_s": 1.0, "level": level, "friction_scale": scale, "contact": contact,
                                   "orientation": orient, "psi0": psi, "restitution": e, "aero": "nominal", "folded": "cosine_fade",
                                   "spring": spring, "theta0_deg": 95.0})
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(boundary, states))
    out = m13.PRIV / f"boundary_{spring}.json"
    out.write_text(json.dumps(rows, indent=1, default=float) + "\n", encoding="utf-8")
    found = [r["boundary_s"] for r in rows if isinstance(r["boundary_s"], float)]
    print(spring, len(rows), "states;", len(found), "with a boundary; longest", max(found) if found else None,
          "; none:", sum(1 for r in rows if r["boundary_s"] is None), "; unresolved runs:", sum(len(r["unresolved_runs_s"]) for r in rows))


if __name__ == "__main__":
    main(sys.argv[1:])
